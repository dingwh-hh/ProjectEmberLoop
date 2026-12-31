using System.Globalization;
using System.Text;

namespace Core.Roguelike;

/// <summary>Kind of an obstacle in the room collision layer (docs/design/roguelike-core.md 4.11.1).</summary>
public enum ObstacleKind
{
    /// <summary>32 px wall band around the room (top / bottom / left / right).</summary>
    Wall = 0,

    /// <summary>Street building; TypeIndex 0..5 = building 01..06 (collision rect is the body, canvas minus 8 px shadow).</summary>
    Building = 1,

    /// <summary>Street car; TypeIndex 0..5 = car 01..06; Facing 0 = right, 1 = left.</summary>
    Car = 2,

    /// <summary>
    /// Street traffic light baked into scene_street_01.png; TypeIndex 0 = north green (facing south),
    /// 1 = south red (facing north); Facing 0 = head facing south, 1 = head facing north.
    /// </summary>
    TrafficLight = 3,
}

/// <summary>Axis-aligned obstacle rectangle in integer map pixels (fixed order: walls, buildings, cars, traffic lights).</summary>
public readonly record struct Obstacle(int X, int Y, int Width, int Height, ObstacleKind Kind, int TypeIndex, int Facing)
{
    public float Left => X;

    public float Top => Y;

    public float Right => X + Width;

    public float Bottom => Y + Height;

    public bool FacingLeft => Facing == 1;
}

/// <summary>Deterministic room point (spawn point / entry point / summon landing point).</summary>
public readonly record struct RoomPoint(float X, float Y);

/// <summary>
/// Deterministic room layout + movement collision for one room (docs/design/roguelike-core.md 4.11 / 6.5):
/// wall bands (both themes), street buildings / cars (canvas placement algorithm ported from the former
/// presentation layer, collision rects are the body sizes), entry avoidance zones, preset spawn points,
/// circle-vs-AABB push-out (axis-split slide), summon legal points and dash travel distance.
/// Pure functions of (room id, theme, merchant, buff points): never consumes random numbers.
/// </summary>
public sealed class RoomLayout
{
    public const string ThemeStreet = "street";
    public const string ThemeSubway = "subway";

    public const int MapWidth = 960;
    public const int MapHeight = 540;

    // Walkable inner region [32, 928] x [32, 512]; the bottom band is written as y >= 512 (visible 28 px).
    public const float InnerLeft = 32f;
    public const float InnerTop = 32f;
    public const float InnerRight = 928f;
    public const float InnerBottom = 512f;

    public const float PlayerEntryX = 480f;
    public const float PlayerEntryY = 270f;
    public const float BossEntryX = 480f;
    public const float BossEntryY = 135f;

    public const float PlayerRadius = 24f;
    public const float RegularRadius = 24f;
    public const float BossRadius = 48f;
    public const float SpawnRadius = 32f;
    public const float SummonRadius = 24f;
    public const int SpawnGridStep = 64;
    public const int SummonSpacing = 48;

    private const int SpawnGridCols = 14; // x = 64, 128, ..., 896
    private const int SpawnGridRows = 7;  // y = 64, 128, ..., 448
    private const int CarCanvasWidth = 72;
    private const int CarCanvasHeight = 40;
    private const int CarBodyWidth = 64;
    private const int CarBodyHeight = 32;

    // Traffic light body rects baked into scene_street_01.png (design 4.11.1; shadow / glow excluded).
    private const int NorthLightX = 851;
    private const int NorthLightY = 171;
    private const int NorthLightWidth = 14;
    private const int NorthLightHeight = 45;
    private const int SouthLightX = 773;
    private const int SouthLightY = 441;
    private const int SouthLightWidth = 14;
    private const int SouthLightHeight = 44;

    // Building canvas sizes (placement) and body sizes (collision), index 0..5 = building 01..06.
    private static readonly (int Width, int Height)[] BuildingCanvas =
    {
        (72, 72), (72, 104), (104, 72), (72, 72), (72, 72), (104, 104),
    };

    private static readonly (int Width, int Height)[] BuildingBody =
    {
        (64, 64), (64, 96), (96, 64), (64, 64), (64, 64), (96, 96),
    };

    private readonly Obstacle[] _obstacles;

    /// <summary>Builds a layout from explicit obstacles / spawn points (tests and presentation probes).</summary>
    public RoomLayout(IReadOnlyList<Obstacle> obstacles, IReadOnlyList<RoomPoint> spawnPoints)
    {
        ArgumentNullException.ThrowIfNull(obstacles);
        ArgumentNullException.ThrowIfNull(spawnPoints);
        _obstacles = obstacles.ToArray();
        SpawnPoints = spawnPoints.ToArray();
        LayoutHash8 = ComputeLayoutHash8(_obstacles);
    }

    private RoomLayout(Obstacle[] obstacles, RoomPoint[] spawnPoints)
    {
        _obstacles = obstacles;
        SpawnPoints = spawnPoints;
        LayoutHash8 = ComputeLayoutHash8(_obstacles);
    }

    /// <summary>Obstacles in fixed order: 4 wall bands (top, bottom, left, right) -> 6 buildings -> 6 cars -> 2 traffic lights.</summary>
    public IReadOnlyList<Obstacle> Obstacles => _obstacles;

    /// <summary>Preset spawn points ordered by hash(RoomId + ":spawn", gridIndex) ascending (tie: grid index).</summary>
    public IReadOnlyList<RoomPoint> SpawnPoints { get; }

    /// <summary>8 uppercase hex digits identifying the obstacle set (part of the StateHash).</summary>
    public string LayoutHash8 { get; }

    public static RoomPoint PlayerEntryPoint => new(PlayerEntryX, PlayerEntryY);

    public static RoomPoint BossEntryPoint => new(BossEntryX, BossEntryY);

    // ---------- stable hash (FNV-1a variant ported from the former main.gd _stable_hash) ----------

    public static uint StableHash(string text, int a = 0, int b = 0)
    {
        uint h = 2166136261u;
        foreach (byte value in Encoding.UTF8.GetBytes(text))
        {
            h = unchecked((h ^ value) * 16777619u);
        }

        h = unchecked((h ^ (uint)(a & 0xFFFF)) * 16777619u);
        h = unchecked((h ^ (uint)(b & 0xFFFF)) * 16777619u);
        h ^= h >> 16;
        h = unchecked((h ^ ((uint)b << 8) ^ ((uint)a << 16)) * 16777619u);
        h ^= h >> 13;
        return h;
    }

    // ---------- layout generation ----------

    /// <summary>
    /// Generates the room layout: 4 wall bands for every theme, plus 6 buildings, 6 cars and 2 fixed traffic
    /// lights (north green, south red) for street rooms (18 obstacles; subway 4). Placement uses the original
    /// presentation algorithm (canvas sizes, hash strings and ordering) with the merchant / buff / player-entry /
    /// boss-entry avoidance zones; the deterministic fallback shifts a piece past a blocking zone instead of
    /// dropping it so street rooms always keep 6 buildings + 6 cars. Traffic lights are fixed and never enter
    /// the placement avoidance zones.
    /// </summary>
    public static RoomLayout Create(RoguelikeRoomConfig room, string theme, int merchantX, int merchantY)
    {
        ArgumentNullException.ThrowIfNull(room);
        return Create(room.Id, theme, merchantX, merchantY, room.BuffPoints);
    }

    public static RoomLayout Create(
        string roomId,
        string theme,
        int merchantX,
        int merchantY,
        IReadOnlyList<RoguelikeBuffPointConfig>? buffPoints)
    {
        var obstacles = new List<Obstacle>(18)
        {
            // Wall bands: fixed order top -> bottom -> left -> right; no door openings.
            new(0, 0, MapWidth, 32, ObstacleKind.Wall, 0, 0),
            new(0, 512, MapWidth, 28, ObstacleKind.Wall, 1, 0),
            new(0, 0, 32, MapHeight, ObstacleKind.Wall, 2, 0),
            new(928, 0, 32, MapHeight, ObstacleKind.Wall, 3, 0),
        };

        if (string.Equals(theme, ThemeStreet, StringComparison.Ordinal))
        {
            AddStreetProps(obstacles, roomId, merchantX, merchantY, buffPoints);
        }

        var candidates = new List<(uint Hash, int Index, RoomPoint Point)>();
        for (int row = 0; row < SpawnGridRows; row++)
        {
            for (int col = 0; col < SpawnGridCols; col++)
            {
                float x = 64 + col * SpawnGridStep;
                float y = 64 + row * SpawnGridStep;
                int gridIndex = row * SpawnGridCols + col;
                if (CircleBlocked(x, y, SpawnRadius, obstacles))
                {
                    continue;
                }

                candidates.Add((StableHash(roomId + ":spawn", gridIndex), gridIndex, new RoomPoint(x, y)));
            }
        }

        candidates.Sort((a, b) =>
        {
            int cmp = a.Hash.CompareTo(b.Hash);
            if (cmp != 0)
            {
                return cmp;
            }

            return a.Index.CompareTo(b.Index);
        });

        var spawnPoints = new RoomPoint[candidates.Count];
        for (int i = 0; i < candidates.Count; i++)
        {
            spawnPoints[i] = candidates[i].Point;
        }

        return new RoomLayout(obstacles.ToArray(), spawnPoints);
    }

    private static void AddStreetProps(
        List<Obstacle> obstacles,
        string roomId,
        int merchantX,
        int merchantY,
        IReadOnlyList<RoguelikeBuffPointConfig>? buffPoints)
    {
        var blocked = new List<RectI>
        {
            new(merchantX - 48, merchantY - 48, 96, 96),
            new(440, 230, 80, 80),   // player entry (480, 270): radius 24 + 16 px margin
            new(416, 71, 128, 128),  // boss entry (480, 135): radius 48 + 16 px margin
        };

        if (buffPoints is not null)
        {
            foreach (var point in buffPoints)
            {
                blocked.Add(new RectI(point.X - 16, point.Y - 16, 32, 32));
            }
        }

        // ----- buildings: 6 pieces (types 01-06 once each), x in [40, 876], top y in [44, 64], gaps >= 12.
        var buildingOrder = new (uint Hash, int Index)[6];
        for (int i = 0; i < 6; i++)
        {
            buildingOrder[i] = (StableHash(roomId + ":building_order", i), i);
        }

        Array.Sort(buildingOrder, CompareHashIndex);

        int minTotal = 12 * 5;
        foreach (var entry in buildingOrder)
        {
            minTotal += BuildingCanvas[entry.Index].Width;
        }

        int slack = Math.Max(0, 876 - 40 - minTotal);
        var buildings = new List<(int TypeIndex, RectI Canvas)>();
        bool buildingDone = false;
        for (int attempt = 0; attempt < 16 && !buildingDone; attempt++)
        {
            int cursor = 40;
            int remaining = slack;
            if (remaining > 0)
            {
                int lead = (int)(StableHash(roomId + ":building_lead", attempt) % (uint)(remaining + 1));
                cursor += lead;
                remaining -= lead;
            }

            var placed = new List<(int TypeIndex, RectI Canvas)>(6);
            bool valid = true;
            for (int k = 0; k < 6; k++)
            {
                int typeIdx = buildingOrder[k].Index;
                var size = BuildingCanvas[typeIdx];
                if (k > 0)
                {
                    int extra = 0;
                    if (remaining > 0)
                    {
                        extra = (int)(StableHash(roomId + ":building_gap", attempt, k) % (uint)(remaining + 1));
                        remaining -= extra;
                    }

                    cursor += 12 + extra;
                }

                int topY = 44 + (int)(StableHash(roomId + ":building_y", attempt, typeIdx) % 21u);
                var rect = new RectI(cursor, topY, size.Width, size.Height);
                if (IsBlocked(rect, blocked))
                {
                    valid = false;
                    break;
                }

                placed.Add((typeIdx, rect));
                cursor += size.Width;
            }

            if (valid)
            {
                buildings = placed;
                buildingDone = true;
            }
        }

        if (!buildingDone)
        {
            // Deterministic fallback when every randomized layout collides: pack left-to-right. A piece that
            // hits an avoidance zone (merchant / buff / entry) is shifted right past the blocking rect and
            // retried; it is skipped only when it cannot fit before x = 876 any more.
            int cursor = 40;
            for (int k = 0; k < 6; k++)
            {
                int typeIdx = buildingOrder[k].Index;
                var size = BuildingCanvas[typeIdx];
                int topY = 44 + (int)(StableHash(roomId + ":building_y", 99, typeIdx) % 21u);
                while (cursor + size.Width <= 876)
                {
                    var rect = new RectI(cursor, topY, size.Width, size.Height);
                    int jumpTo = cursor;
                    foreach (var zone in blocked)
                    {
                        if (RectI.Overlaps(rect, zone) && zone.Right > jumpTo)
                        {
                            jumpTo = zone.Right;
                        }
                    }

                    if (jumpTo > cursor)
                    {
                        cursor = jumpTo;
                        continue;
                    }

                    buildings.Add((typeIdx, rect));
                    cursor += size.Width + 12;
                    break;
                }
            }
        }

        foreach (var (typeIdx, canvas) in buildings)
        {
            var body = BuildingBody[typeIdx];
            obstacles.Add(new Obstacle(
                canvas.X,
                canvas.Y,
                body.Width,
                body.Height,
                ObstacleKind.Building,
                typeIdx,
                0));
        }

        // ----- cars: 6 pieces (types 01-06 once each), canvas x in [72, 720], y in [208, 420].
        var carBlocked = new List<RectI>(blocked) { new(788, 0, 64, 540) };
        var carCells = new List<(uint Hash, int Col, int Row)>();
        for (int row = 0; row < 5; row++)
        {
            for (int col = 0; col < 9; col++)
            {
                int x = 72 + col * CarCanvasWidth;
                int y = 208 + row * CarCanvasHeight;
                if (x + CarCanvasWidth > 740)
                {
                    continue;
                }

                if (IsBlocked(new RectI(x, y, CarCanvasWidth, CarCanvasHeight), carBlocked))
                {
                    continue;
                }

                carCells.Add((StableHash(roomId + ":car_cell", col, row), col, row));
            }
        }

        carCells.Sort((a, b) =>
        {
            int cmp = a.Hash.CompareTo(b.Hash);
            if (cmp != 0)
            {
                return cmp;
            }

            cmp = a.Col.CompareTo(b.Col);
            return cmp != 0 ? cmp : a.Row.CompareTo(b.Row);
        });

        var carOrder = new (uint Hash, int Index)[6];
        for (int i = 0; i < 6; i++)
        {
            carOrder[i] = (StableHash(roomId + ":car_order", i), i);
        }

        Array.Sort(carOrder, CompareHashIndex);

        int cellIndex = 0;
        foreach (var entry in carOrder)
        {
            if (cellIndex >= carCells.Count)
            {
                break;
            }

            var cell = carCells[cellIndex];
            cellIndex++;
            int typeIdx = entry.Index;
            int x = 72 + cell.Col * CarCanvasWidth;
            int y = 208 + cell.Row * CarCanvasHeight;
            int facing = (StableHash(roomId + ":car_dir", typeIdx) % 2u) == 1u ? 1 : 0;
            obstacles.Add(new Obstacle(
                x,
                y,
                CarBodyWidth,
                CarBodyHeight,
                ObstacleKind.Car,
                typeIdx,
                facing));
        }

        // ----- traffic lights: 2 fixed obstacles (north green -> south red), every street room, never RNG.
        obstacles.Add(new Obstacle(
            NorthLightX,
            NorthLightY,
            NorthLightWidth,
            NorthLightHeight,
            ObstacleKind.TrafficLight,
            0,
            0));
        obstacles.Add(new Obstacle(
            SouthLightX,
            SouthLightY,
            SouthLightWidth,
            SouthLightHeight,
            ObstacleKind.TrafficLight,
            1,
            1));
    }

    private static int CompareHashIndex((uint Hash, int Index) a, (uint Hash, int Index) b)
    {
        int cmp = a.Hash.CompareTo(b.Hash);
        return cmp != 0 ? cmp : a.Index.CompareTo(b.Index);
    }

    private static bool IsBlocked(RectI rect, List<RectI> blocked)
    {
        foreach (var zone in blocked)
        {
            if (RectI.Overlaps(rect, zone))
            {
                return true;
            }
        }

        return false;
    }

    public static string ComputeLayoutHash8(IReadOnlyList<Obstacle> obstacles)
    {
        ArgumentNullException.ThrowIfNull(obstacles);
        uint h = 2166136261u;
        foreach (var o in obstacles)
        {
            unchecked
            {
                h = (h ^ (uint)o.X) * 16777619u;
                h = (h ^ (uint)o.Y) * 16777619u;
                h = (h ^ (uint)o.Width) * 16777619u;
                h = (h ^ (uint)o.Height) * 16777619u;
                h = (h ^ (uint)(int)o.Kind) * 16777619u;
                h = (h ^ (uint)o.TypeIndex) * 16777619u;
                h = (h ^ (uint)o.Facing) * 16777619u;
            }
        }

        return h.ToString("X8", CultureInfo.InvariantCulture);
    }

    // ---------- circle vs AABB collision ----------

    public static bool CircleBlocked(float x, float y, float radius, IReadOnlyList<Obstacle> obstacles)
    {
        float r2 = radius * radius;
        for (int i = 0; i < obstacles.Count; i++)
        {
            if (DistanceSquaredPointToRect(x, y, obstacles[i]) < r2)
            {
                return true;
            }
        }

        return false;
    }

    public bool CircleBlocked(float x, float y, float radius) => CircleBlocked(x, y, radius, _obstacles);

    public static float DistancePointToRect(float x, float y, Obstacle o)
    {
        float cx = Math.Clamp(x, o.Left, o.Right);
        float cy = Math.Clamp(y, o.Top, o.Bottom);
        float dx = x - cx;
        float dy = y - cy;
        return MathF.Sqrt(dx * dx + dy * dy);
    }

    /// <summary>Minimum distance from (x, y) to the closest obstacle (walls included).</summary>
    public float DistanceToNearestObstacle(float x, float y)
    {
        float best = float.PositiveInfinity;
        for (int i = 0; i < _obstacles.Length; i++)
        {
            float d = DistancePointToRect(x, y, _obstacles[i]);
            if (d < best)
            {
                best = d;
            }
        }

        return best;
    }

    /// <summary>
    /// Axis-split movement (X first, then Y) with push-out along each moved axis in fixed obstacle order:
    /// the blocked axis stops while the other axis keeps going = sliding along the obstacle. Resolving each
    /// axis on its own (rounded corners use the horizontal / vertical clearance at the other coordinate)
    /// keeps a circle from being squeezed sideways into an adjacent obstacle. Returns true when pushed.
    /// </summary>
    public static bool MoveCircle(ref float x, ref float y, float dx, float dy, float radius, IReadOnlyList<Obstacle> obstacles)
    {
        bool pushed = false;
        float px = x + dx;
        float py = y;
        pushed |= ResolveAxisX(ref px, py, radius, obstacles);
        py += dy;
        pushed |= ResolveAxisY(px, ref py, radius, obstacles);
        x = px;
        y = py;
        return pushed;
    }

    public bool MoveCircle(ref float x, ref float y, float dx, float dy, float radius) =>
        MoveCircle(ref x, ref y, dx, dy, radius, _obstacles);

    private static bool ResolveAxisX(ref float x, float y, float radius, IReadOnlyList<Obstacle> obstacles)
    {
        bool pushed = false;
        float r2 = radius * radius;
        for (int i = 0; i < obstacles.Count; i++)
        {
            var o = obstacles[i];
            if (y <= o.Top - radius || y >= o.Bottom + radius)
            {
                continue;
            }

            float clear;
            if (y >= o.Top && y <= o.Bottom)
            {
                clear = radius;
            }
            else
            {
                float dy = y < o.Top ? o.Top - y : y - o.Bottom;
                if (dy >= radius)
                {
                    continue;
                }

                clear = MathF.Sqrt(r2 - dy * dy);
            }

            float left = o.Left - clear;
            float right = o.Right + clear;
            if (x <= left || x >= right)
            {
                continue;
            }

            x = x - left <= right - x ? left : right;
            pushed = true;
        }

        return pushed;
    }

    private static bool ResolveAxisY(float x, ref float y, float radius, IReadOnlyList<Obstacle> obstacles)
    {
        bool pushed = false;
        float r2 = radius * radius;
        for (int i = 0; i < obstacles.Count; i++)
        {
            var o = obstacles[i];
            if (x <= o.Left - radius || x >= o.Right + radius)
            {
                continue;
            }

            float clear;
            if (x >= o.Left && x <= o.Right)
            {
                clear = radius;
            }
            else
            {
                float dx = x < o.Left ? o.Left - x : x - o.Right;
                if (dx >= radius)
                {
                    continue;
                }

                clear = MathF.Sqrt(r2 - dx * dx);
            }

            float top = o.Top - clear;
            float bottom = o.Bottom + clear;
            if (y <= top || y >= bottom)
            {
                continue;
            }

            y = y - top <= bottom - y ? top : bottom;
            pushed = true;
        }

        return pushed;
    }

    private static float DistanceSquaredPointToRect(float x, float y, in Obstacle o)
    {
        float cx = Math.Clamp(x, o.Left, o.Right);
        float cy = Math.Clamp(y, o.Top, o.Bottom);
        float dx = x - cx;
        float dy = y - cy;
        return dx * dx + dy * dy;
    }

    // ---------- summon landing points (design 4.11.3) ----------

    /// <summary>
    /// Landing points for a boss summon: for summon i (0-based) the nominal side is left for even i /
    /// right for odd i at 48 * (i / 2 + 1) px from the boss; if illegal, search outward on the same side
    /// (48 px steps), then on the other side from 48 px. A side is void once the candidate x leaves the
    /// walkable inner region [32, 928]; no clamping. Returns null when neither side has a legal point.
    /// </summary>
    public static RoomPoint? FindSummonPoint(
        IReadOnlyList<Obstacle> obstacles,
        float bossX,
        float bossY,
        int summonIndex,
        IReadOnlyList<RoomPoint> occupied)
    {
        ArgumentNullException.ThrowIfNull(obstacles);
        ArgumentNullException.ThrowIfNull(occupied);
        bool preferLeft = summonIndex % 2 == 0;
        int nominalDistance = SummonSpacing * (summonIndex / 2 + 1);
        for (int pass = 0; pass < 2; pass++)
        {
            bool left = pass == 0 ? preferLeft : !preferLeft;
            int distance = pass == 0 ? nominalDistance : SummonSpacing;
            for (; ; distance += SummonSpacing)
            {
                float x = left ? bossX - distance : bossX + distance;
                if (x < InnerLeft || x > InnerRight)
                {
                    break;
                }

                if (CircleBlocked(x, bossY, SummonRadius, obstacles) || IsOccupied(occupied, x, bossY))
                {
                    continue;
                }

                return new RoomPoint(x, bossY);
            }
        }

        return null;
    }

    public IReadOnlyList<RoomPoint> FindSummonPoints(float bossX, float bossY, int count)
    {
        var result = new List<RoomPoint>();
        if (count <= 0)
        {
            return result;
        }

        for (int i = 0; i < count; i++)
        {
            var point = FindSummonPoint(_obstacles, bossX, bossY, i, result);
            if (point.HasValue)
            {
                result.Add(point.Value);
            }
        }

        return result;
    }

    private static bool IsOccupied(IReadOnlyList<RoomPoint> occupied, float x, float y)
    {
        for (int i = 0; i < occupied.Count; i++)
        {
            if (MathF.Abs(occupied[i].X - x) <= 0.5f && MathF.Abs(occupied[i].Y - y) <= 0.5f)
            {
                return true;
            }
        }

        return false;
    }

    // ---------- dash corridor (design 4.10.7 / 4.11.2) ----------

    /// <summary>
    /// Distance a circle of <paramref name="radius"/> can travel from (x, y) along (dirX, dirY) before
    /// touching any obstacle (circle tangent to the body rect) or the map boundary, capped at maxDistance.
    /// Used for the boss dash warning corridor truncation and as the dash stop oracle.
    /// </summary>
    public float ClearTravelDistance(float x, float y, float dirX, float dirY, float radius, float maxDistance)
    {
        float len = MathF.Sqrt(dirX * dirX + dirY * dirY);
        if (len <= 1e-6f || maxDistance <= 0f)
        {
            return 0f;
        }

        float dx = dirX / len;
        float dy = dirY / len;
        float best = maxDistance;
        if (dx > 1e-6f)
        {
            best = MathF.Min(best, (MapWidth - x) / dx);
        }
        else if (dx < -1e-6f)
        {
            best = MathF.Min(best, (0f - x) / dx);
        }

        if (dy > 1e-6f)
        {
            best = MathF.Min(best, (MapHeight - y) / dy);
        }
        else if (dy < -1e-6f)
        {
            best = MathF.Min(best, (0f - y) / dy);
        }

        for (int i = 0; i < _obstacles.Length; i++)
        {
            float t = RayCircleRectDistance(x, y, dx, dy, radius, _obstacles[i]);
            if (t < best)
            {
                best = t;
            }
        }

        return MathF.Max(0f, best);
    }

    /// <summary>Ray distance from the circle center to first contact with a body rect (rounded corners).</summary>
    private static float RayCircleRectDistance(float ox, float oy, float dx, float dy, float radius, in Obstacle o)
    {
        if (DistanceSquaredPointToRect(ox, oy, o) < radius * radius)
        {
            return 0f;
        }

        float minX = o.Left - radius;
        float maxX = o.Right + radius;
        float minY = o.Top - radius;
        float maxY = o.Bottom + radius;
        float tMin = float.NegativeInfinity;
        float tMax = float.PositiveInfinity;
        if (MathF.Abs(dx) < 1e-6f)
        {
            if (ox < minX || ox > maxX)
            {
                return float.PositiveInfinity;
            }
        }
        else
        {
            float t1 = (minX - ox) / dx;
            float t2 = (maxX - ox) / dx;
            if (t1 > t2)
            {
                (t1, t2) = (t2, t1);
            }

            tMin = MathF.Max(tMin, t1);
            tMax = MathF.Min(tMax, t2);
            if (tMax < tMin)
            {
                return float.PositiveInfinity;
            }
        }

        if (MathF.Abs(dy) < 1e-6f)
        {
            if (oy < minY || oy > maxY)
            {
                return float.PositiveInfinity;
            }
        }
        else
        {
            float t1 = (minY - oy) / dy;
            float t2 = (maxY - oy) / dy;
            if (t1 > t2)
            {
                (t1, t2) = (t2, t1);
            }

            tMin = MathF.Max(tMin, t1);
            tMax = MathF.Min(tMax, t2);
            if (tMax < tMin)
            {
                return float.PositiveInfinity;
            }
        }

        float t0 = MathF.Max(tMin, 0f);
        if (t0 > tMax)
        {
            return float.PositiveInfinity;
        }

        float px = ox + dx * t0;
        float py = oy + dy * t0;
        float tolerance = radius + 1e-3f;
        if (DistanceSquaredPointToRect(px, py, o) <= tolerance * tolerance)
        {
            return t0;
        }

        // Rounded corner: the ray entered the expanded AABB in a corner quadrant and hits the corner circle.
        float cx = px <= o.Left ? o.Left : o.Right;
        float cy = py <= o.Top ? o.Top : o.Bottom;
        float fox = ox - cx;
        float foy = oy - cy;
        float a = dx * dx + dy * dy;
        float b = 2f * (fox * dx + foy * dy);
        float c = fox * fox + foy * foy - radius * radius;
        float disc = b * b - 4f * a * c;
        if (disc < 0f)
        {
            return float.PositiveInfinity;
        }

        float root = MathF.Sqrt(disc);
        float tA = (-b - root) / (2f * a);
        float tB = (-b + root) / (2f * a);
        if (tA >= 0f)
        {
            return tA;
        }

        return tB >= 0f ? tB : float.PositiveInfinity;
    }

    // ---------- integer rect helper for placement ----------

    private readonly record struct RectI(int X, int Y, int W, int H)
    {
        public int Right => X + W;

        public int Bottom => Y + H;

        /// <summary>Strict overlap (touching edges does not overlap), same as Godot Rect2.intersects.</summary>
        public static bool Overlaps(RectI a, RectI b) =>
            a.X < b.Right && a.Right > b.X && a.Y < b.Bottom && a.Bottom > b.Y;
    }
}
