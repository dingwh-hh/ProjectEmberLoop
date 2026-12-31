namespace Core.Roguelike;

/// <summary>
/// Deterministic grid pathfinding for room enemies (docs/design/roguelike-core.md §4.11.5 / §6.5):
/// 32 px cells over the walkable inner region [32, 928] x [32, 512] (28 x 15 = 420 cells, cell centre
/// x = 48 + 32 c, y = 48 + 32 r); a cell is walkable when !CircleBlocked(cell centre, radius tier).
/// Each radius tier (24 regular / summons, 48 boss) has a 4-neighbour BFS backwards distance field rooted
/// at the player's nearest walkable cell (dist = steps to the player cell, -1 = unreachable).
/// The 4-neighbour order is fixed to 上 (0,-1) -> 下 (0,1) -> 左 (-1,0) -> 右 (1,0) for both the BFS
/// expansion and the downhill neighbour choice (first matching cell wins).
/// The fields are a derived cache keyed by room + player cell + radius tier: rebuilt when the player cell
/// changes or on EnterRoom (a fresh grid is created per room and dropped on room change / restart), and
/// never part of the StateHash. The 48 tier is computed lazily only while a boss is alive and in Interval.
/// </summary>
public sealed class NavGrid
{
    /// <summary>Cell size in pixels (32 px grid over [32, 928] x [32, 512]).</summary>
    public const int NavCellSize = 32;

    /// <summary>Columns of the inner region: (928 - 32) / 32 = 28.</summary>
    public const int NavCols = 28;

    /// <summary>Rows of the inner region: (512 - 32) / 32 = 15.</summary>
    public const int NavRows = 15;

    /// <summary>Total cells: 28 x 15 = 420.</summary>
    public const int NavCellCount = NavCols * NavRows;

    /// <summary>Radius tier for regular enemies / summons (24 px).</summary>
    public const float NavRegularRadius = RoomLayout.RegularRadius;

    /// <summary>Radius tier for bosses (48 px).</summary>
    public const float NavBossRadius = RoomLayout.BossRadius;

    // Inner region origin and cell-centre offset (cell c centre x = 32 + 16 + 32 c = 48 + 32 c).
    private const int OriginX = 32;
    private const int OriginY = 32;
    private const int CenterOffset = 16;

    private readonly RoomLayout _layout;
    private readonly bool[] _walkableRegular = new bool[NavCellCount];
    private readonly bool[] _walkableBoss = new bool[NavCellCount];
    private readonly int[] _distRegular = new int[NavCellCount];
    private readonly int[] _distBoss = new int[NavCellCount];
    private readonly int[] _queue = new int[NavCellCount];

    private int _playerCellRegular = -1;
    private int _playerCellBoss = -1;
    private bool _regularFieldValid;
    private bool _bossFieldValid;

    public NavGrid(string roomId, RoomLayout layout)
    {
        ArgumentNullException.ThrowIfNull(layout);
        RoomId = roomId ?? string.Empty;
        _layout = layout;
        for (int cell = 0; cell < NavCellCount; cell++)
        {
            float cx = CellCenterX(cell);
            float cy = CellCenterY(cell);
            _walkableRegular[cell] = !RoomLayout.CircleBlocked(cx, cy, NavRegularRadius, _layout.Obstacles);
            _walkableBoss[cell] = !RoomLayout.CircleBlocked(cx, cy, NavBossRadius, _layout.Obstacles);
        }

        Array.Fill(_distRegular, -1);
        Array.Fill(_distBoss, -1);
    }

    /// <summary>Room id this grid was built for (part of the cache key; a new grid replaces it per room).</summary>
    public string RoomId { get; }

    /// <summary>Layout whose obstacles define the walkable cells.</summary>
    public RoomLayout Layout => _layout;

    /// <summary>True once the regular (24) distance field is built for the current player cell.</summary>
    public bool HasRegularField => _regularFieldValid;

    /// <summary>True once the boss (48) distance field is built (lazy: only while a boss is chasing).</summary>
    public bool HasBossField => _bossFieldValid;

    /// <summary>Player cell the regular field was built from (-1 when the player cannot be mapped).</summary>
    public int PlayerCellRegular => _playerCellRegular;

    /// <summary>Player cell the boss field was built from (-1 when unmapped / not built yet).</summary>
    public int PlayerCellBoss => _playerCellBoss;

    /// <summary>Cell centre x = 48 + 32 * col (col = 0..27).</summary>
    public static float CellCenterX(int cell) => OriginX + CenterOffset + (NavCellSize * (cell % NavCols));

    /// <summary>Cell centre y = 48 + 32 * row (row = 0..14).</summary>
    public static float CellCenterY(int cell) => OriginY + CenterOffset + (NavCellSize * (cell / NavCols));

    /// <summary>Cell index of (col, row).</summary>
    public static int CellIndex(int col, int row) => (row * NavCols) + col;

    /// <summary>Cell column of a cell index.</summary>
    public static int CellCol(int cell) => cell % NavCols;

    /// <summary>Cell row of a cell index.</summary>
    public static int CellRow(int cell) => cell / NavCols;

    /// <summary>True when the radius uses the boss tier (48) rather than the regular tier (24).</summary>
    public static bool IsBossTier(float radius) => radius > NavRegularRadius;

    /// <summary>Walkable flag of a cell in the regular (24) tier.</summary>
    public bool IsWalkableRegular(int cell) => _walkableRegular[cell];

    /// <summary>Walkable flag of a cell in the boss (48) tier.</summary>
    public bool IsWalkableBoss(int cell) => _walkableBoss[cell];

    /// <summary>Distance field value of a cell in the regular (24) tier (-1 = unreachable).</summary>
    public int DistanceRegular(int cell) => _distRegular[cell];

    /// <summary>Distance field value of a cell in the boss (48) tier (-1 = unreachable).</summary>
    public int DistanceBoss(int cell) => _distBoss[cell];

    /// <summary>
    /// Tracks the player position: maps it to the nearest walkable cell per radius tier and rebuilds a
    /// field only when the cached player cell changed (cache key = room + player cell + radius tier).
    /// <paramref name="needBossField"/> is true while a boss is alive in its Interval chase state; the 48
    /// tier is otherwise never built.
    /// </summary>
    public void UpdatePlayer(float playerX, float playerY, bool needBossField)
    {
        int regularCell = NearestWalkableCell(playerX, playerY, bossTier: false);
        if (!_regularFieldValid || regularCell != _playerCellRegular)
        {
            _playerCellRegular = regularCell;
            _regularFieldValid = BuildField(_walkableRegular, _distRegular, regularCell);
        }

        if (needBossField)
        {
            int bossCell = NearestWalkableCell(playerX, playerY, bossTier: true);
            if (!_bossFieldValid || bossCell != _playerCellBoss)
            {
                _playerCellBoss = bossCell;
                _bossFieldValid = BuildField(_walkableBoss, _distBoss, bossCell);
            }
        }
    }

    /// <summary>Nearest walkable cell (centre distance) to (x, y) in the given radius tier; -1 when none exists.</summary>
    public int NearestWalkableCell(float x, float y, float radius) =>
        NearestWalkableCell(x, y, IsBossTier(radius));

    private int NearestWalkableCell(float x, float y, bool bossTier)
    {
        bool[] walkable = bossTier ? _walkableBoss : _walkableRegular;
        int col = Math.Clamp((int)MathF.Floor((x - OriginX) / NavCellSize), 0, NavCols - 1);
        int row = Math.Clamp((int)MathF.Floor((y - OriginY) / NavCellSize), 0, NavRows - 1);
        int best = -1;
        float bestSquared = float.MaxValue;
        int maxRing = Math.Max(NavCols, NavRows);
        for (int ring = 0; ring <= maxRing; ring++)
        {
            if (best >= 0 && ((ring - 1) * NavCellSize) + 2f >= MathF.Sqrt(bestSquared))
            {
                break;
            }

            int c0 = col - ring;
            int c1 = col + ring;
            int r0 = row - ring;
            int r1 = row + ring;
            for (int r = r0; r <= r1; r++)
            {
                if (r < 0 || r >= NavRows)
                {
                    continue;
                }

                for (int c = c0; c <= c1; c++)
                {
                    if (ring > 0 && c != c0 && c != c1 && r != r0 && r != r1)
                    {
                        continue;
                    }

                    if (c < 0 || c >= NavCols)
                    {
                        continue;
                    }

                    int cell = (r * NavCols) + c;
                    if (!walkable[cell])
                    {
                        continue;
                    }

                    float dx = CellCenterX(cell) - x;
                    float dy = CellCenterY(cell) - y;
                    float squared = (dx * dx) + (dy * dy);
                    if (squared < bestSquared)
                    {
                        bestSquared = squared;
                        best = cell;
                    }
                }
            }
        }

        return best;
    }

    /// <summary>
    /// Downhill neighbour of <paramref name="cell"/>: the first 4-neighbour (order 上, 下, 左, 右) whose
    /// distance equals current - 1; -1 when the cell has no such neighbour (dist &lt;= 0 or unreachable).
    /// </summary>
    public int DownhillNeighbor(int cell, float radius)
    {
        int[] dist = IsBossTier(radius) ? _distBoss : _distRegular;
        int current = dist[cell];
        if (current <= 0)
        {
            return -1;
        }

        int col = cell % NavCols;
        int row = cell / NavCols;
        int target = current - 1;
        // Fixed order: 上 (0,-1) -> 下 (0,1) -> 左 (-1,0) -> 右 (1,0).
        if (row > 0 && dist[cell - NavCols] == target)
        {
            return cell - NavCols;
        }

        if (row < NavRows - 1 && dist[cell + NavCols] == target)
        {
            return cell + NavCols;
        }

        if (col > 0 && dist[cell - 1] == target)
        {
            return cell - 1;
        }

        if (col < NavCols - 1 && dist[cell + 1] == target)
        {
            return cell + 1;
        }

        return -1;
    }

    /// <summary>
    /// Steering target for one enemy (§4.11.5):
    /// - same cell as the player or within one cell (Euclidean distance &lt;= NavCellSize) -> chase the
    ///   player body directly (target = player position);
    /// - otherwise -> centre of the downhill neighbour cell (dist == current - 1, first in the fixed order).
    /// The enemy cell is remapped through the nearest-walkable ring search, so a knockback / push-out that
    /// lands in a non-walkable cell is re-mapped on the next step.
    /// Returns false when navigation is impossible (player cell unmapped / field missing / enemy cell has
    /// dist == -1 / no downhill neighbour): the caller must fall back to straight chase toward the player
    /// with MoveCircle sliding (target is then also the player position).
    /// </summary>
    public bool ResolveTarget(
        float enemyX,
        float enemyY,
        float radius,
        float playerX,
        float playerY,
        out float targetX,
        out float targetY)
    {
        targetX = playerX;
        targetY = playerY;
        bool bossTier = IsBossTier(radius);
        int[] dist = bossTier ? _distBoss : _distRegular;
        bool fieldValid = bossTier ? _bossFieldValid : _regularFieldValid;
        if (!fieldValid)
        {
            return false;
        }

        float pdx = playerX - enemyX;
        float pdy = playerY - enemyY;
        if ((pdx * pdx) + (pdy * pdy) <= (float)NavCellSize * NavCellSize)
        {
            // Within one cell of the player: chase the body directly.
            return true;
        }

        int enemyCell = NearestWalkableCell(enemyX, enemyY, bossTier);
        if (enemyCell < 0)
        {
            return false;
        }

        int current = dist[enemyCell];
        if (current < 0)
        {
            return false;
        }

        int playerCell = bossTier ? _playerCellBoss : _playerCellRegular;
        if (current == 0 || enemyCell == playerCell)
        {
            // Same cell as the player: chase the body directly.
            return true;
        }

        int next = DownhillNeighbor(enemyCell, radius);
        if (next < 0)
        {
            return false;
        }

        targetX = CellCenterX(next);
        targetY = CellCenterY(next);
        return true;
    }

    /// <summary>
    /// Moves one enemy one step toward the resolved target: step = min(maxStep, distance to target), then the
    /// layout's axis-split circle push-out and map clamp (unchanged collision rules). A cell-centre waypoint can sit
    /// exactly tangent to an obstacle (walkable = !CircleBlocked counts tangency as walkable) and float rounding can
    /// wedge the circle on the rounded corner so the step makes no progress; in that case the same step budget first
    /// aligns the smaller-offset axis toward the waypoint coordinate (deterministic, still toward the cell centre)
    /// so the next step can advance along the tangent. Direct / fallback chase (target == player) is untouched.
    /// </summary>
    public void StepChase(
        ref float x,
        ref float y,
        float targetX,
        float targetY,
        float playerX,
        float playerY,
        float radius,
        float maxStep)
    {
        float dx = targetX - x;
        float dy = targetY - y;
        float dist = MathF.Sqrt((dx * dx) + (dy * dy));
        if (dist <= 1e-4f)
        {
            return;
        }

        float step = MathF.Min(maxStep, dist);
        float nx = x;
        float ny = y;
        _layout.MoveCircle(ref nx, ref ny, dx / dist * step, dy / dist * step, radius);
        nx = Math.Clamp(nx, 0f, RoomLayout.MapWidth);
        ny = Math.Clamp(ny, 0f, RoomLayout.MapHeight);
        bool gridWaypoint = targetX != playerX || targetY != playerY;
        if (gridWaypoint)
        {
            float rdx = targetX - nx;
            float rdy = targetY - ny;
            float remaining = MathF.Sqrt((rdx * rdx) + (rdy * rdy));
            if (remaining >= dist - 1e-4f)
            {
                if (MathF.Abs(dx) <= MathF.Abs(dy))
                {
                    _layout.MoveCircle(ref nx, ref ny, Math.Clamp(dx, -step, step), 0f, radius);
                }
                else
                {
                    _layout.MoveCircle(ref nx, ref ny, 0f, Math.Clamp(dy, -step, step), radius);
                }

                nx = Math.Clamp(nx, 0f, RoomLayout.MapWidth);
                ny = Math.Clamp(ny, 0f, RoomLayout.MapHeight);
            }
        }

        x = nx;
        y = ny;
    }

    private bool BuildField(bool[] walkable, int[] dist, int startCell)
    {
        Array.Fill(dist, -1);
        if (startCell < 0 || !walkable[startCell])
        {
            return false;
        }

        int head = 0;
        int tail = 0;
        _queue[tail++] = startCell;
        dist[startCell] = 0;
        while (head < tail)
        {
            int cell = _queue[head++];
            int next = dist[cell] + 1;
            int col = cell % NavCols;
            int row = cell / NavCols;
            // Fixed order: 上 (0,-1) -> 下 (0,1) -> 左 (-1,0) -> 右 (1,0).
            if (row > 0)
            {
                Visit(cell - NavCols, next, walkable, dist, ref tail);
            }

            if (row < NavRows - 1)
            {
                Visit(cell + NavCols, next, walkable, dist, ref tail);
            }

            if (col > 0)
            {
                Visit(cell - 1, next, walkable, dist, ref tail);
            }

            if (col < NavCols - 1)
            {
                Visit(cell + 1, next, walkable, dist, ref tail);
            }
        }

        return true;
    }

    private void Visit(int cell, int distance, bool[] walkable, int[] dist, ref int tail)
    {
        if (walkable[cell] && dist[cell] < 0)
        {
            dist[cell] = distance;
            _queue[tail++] = cell;
        }
    }
}
