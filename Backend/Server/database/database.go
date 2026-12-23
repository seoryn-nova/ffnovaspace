package database

import (
	"context"
	"database/sql"
	"fmt"
	"log"
	"time"

	_ "github.com/jackc/pgx/v5/stdlib"
	"github.com/jmoiron/sqlx"
)

type DB struct {
	*sqlx.DB
}

type Config struct {
	Host     string
	Port     int
	User     string
	Password string
	Database string
	SSLMode  string
	MaxConns int
}

func NewDB(cfg Config) (*DB, error) {
	dsn := fmt.Sprintf(
		"host=%s port=%d user=%s password=%s dbname=%s sslmode=%s",
		cfg.Host, cfg.Port, cfg.User, cfg.Password, cfg.Database, cfg.SSLMode,
	)

	db, err := sqlx.Connect("pgx", dsn)
	if err != nil {
		return nil, fmt.Errorf("failed to connect to database: %w", err)
	}

	db.SetMaxOpenConns(cfg.MaxConns)
	db.SetMaxIdleConns(cfg.MaxConns / 2)
	db.SetConnMaxLifetime(time.Hour)

	// Test connection
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := db.PingContext(ctx); err != nil {
		return nil, fmt.Errorf("failed to ping database: %w", err)
	}

	log.Printf("Database connected: %s:%d/%s", cfg.Host, cfg.Port, cfg.Database)

	return &DB{db}, nil
}

func (d *DB) Close() error {
	return d.DB.Close()
}

// Transaction helper
func (d *DB) WithTx(ctx context.Context, fn func(*sqlx.Tx) error) error {
	tx, err := d.BeginTxx(ctx, nil)
	if err != nil {
		return err
	}

	defer func() {
		if p := recover(); p != nil {
			tx.Rollback()
			panic(p)
		}
	}()

	if err := fn(tx); err != nil {
		if rbErr := tx.Rollback(); rbErr != nil {
			log.Printf("Transaction rollback failed: %v", rbErr)
		}
		return err
	}

	return tx.Commit()
}

// ==================== Account Operations ====================

type Account struct {
	ID              int64     `db:"id"`
	UUID            string    `db:"uuid"`
	Username        string    `db:"username"`
	Email           string    `db:"email"`
	PasswordHash    string    `db:"password_hash"`
	DisplayName     string    `db:"display_name"`
	AvatarID        string    `db:"avatar_id"`
	Level           int       `db:"level"`
	Experience      int64     `db:"experience"`
	CurrencyGold    int       `db:"currency_gold"`
	CurrencyDiamond int       `db:"currency_diamond"`
	CreatedAt       time.Time `db:"created_at"`
	UpdatedAt       time.Time `db:"updated_at"`
	LastLoginAt     *time.Time `db:"last_login_at"`
	IsBanned        bool      `db:"is_banned"`
	BanReason       string    `db:"ban_reason"`
	BanExpiresAt    *time.Time `db:"ban_expires_at"`
}

func (d *DB) CreateAccount(ctx context.Context, username, email, passwordHash, displayName string) (*Account, error) {
	var acc Account
	err := d.QueryRowxContext(ctx, `
		INSERT INTO accounts (username, email, password_hash, display_name)
		VALUES ($1, $2, $3, $4)
		RETURNING id, uuid, username, email, password_hash, display_name, avatar_id, level, experience, currency_gold, currency_diamond, created_at, updated_at, last_login_at, is_banned, ban_reason, ban_expires_at
	`, username, email, passwordHash, displayName).StructScan(&acc)
	return &acc, err
}

func (d *DB) GetAccountByUsername(ctx context.Context, username string) (*Account, error) {
	var acc Account
	err := d.GetContext(ctx, &acc, `
		SELECT id, uuid, username, email, password_hash, display_name, avatar_id, level, experience, currency_gold, currency_diamond, created_at, updated_at, last_login_at, is_banned, ban_reason, ban_expires_at
		FROM accounts WHERE username = $1
	`, username)
	if err == sql.ErrNoRows {
		return nil, nil
	}
	return &acc, err
}

func (d *DB) GetAccountByID(ctx context.Context, id int64) (*Account, error) {
	var acc Account
	err := d.GetContext(ctx, &acc, `
		SELECT id, uuid, username, email, password_hash, display_name, avatar_id, level, experience, currency_gold, currency_diamond, created_at, updated_at, last_login_at, is_banned, ban_reason, ban_expires_at
		FROM accounts WHERE id = $1
	`, id)
	if err == sql.ErrNoRows {
		return nil, nil
	}
	return &acc, err
}

func (d *DB) UpdateAccountLastLogin(ctx context.Context, id int64) error {
	_, err := d.ExecContext(ctx, `
		UPDATE accounts SET last_login_at = NOW() WHERE id = $1
	`, id)
	return err
}

func (d *DB) UpdateAccountCurrency(ctx context.Context, id int64, goldDelta, diamondDelta int) error {
	_, err := d.ExecContext(ctx, `
		UPDATE accounts 
		SET currency_gold = currency_gold + $2, currency_diamond = currency_diamond + $3, updated_at = NOW()
		WHERE id = $1
	`, id, goldDelta, diamondDelta)
	return err
}

func (d *DB) UpdateAccountExperience(ctx context.Context, id int64, expDelta int64) error {
	_, err := d.ExecContext(ctx, `
		UPDATE accounts 
		SET experience = experience + $2, updated_at = NOW()
		WHERE id = $1
	`, id, expDelta)
	return err
}

// ==================== Player Profile Operations ====================

type PlayerProfile struct {
	AccountID            int64     `db:"account_id"`
	TotalMatches         int       `db:"total_matches"`
	TotalWins            int       `db:"total_wins"`
	TotalKills           int       `db:"total_kills"`
	TotalDeaths          int       `db:"total_deaths"`
	TotalAssists         int       `db:"total_assists"`
	TotalDamageDealt     int64     `db:"total_damage_dealt"`
	TotalDistanceTraveled float64  `db:"total_distance_traveled"`
	PlaytimeSeconds      int64     `db:"playtime_seconds"`
	BRMatches            int       `db:"br_matches"`
	BRWins               int       `db:"br_wins"`
	BRTop10              int       `db:"br_top10"`
	BRKills              int       `db:"br_kills"`
	TDMMatches           int       `db:"tdm_matches"`
	TDMWins              int       `db:"tdm_wins"`
	TDMKills             int       `db:"tdm_kills"`
	ControlMatches       int       `db:"control_matches"`
	ControlWins          int       `db:"control_wins"`
	ControlCaptures      int       `db:"control_captures"`
	ARMatches            int       `db:"ar_matches"`
	ARWins               int       `db:"ar_wins"`
	ARMaxLevel           int       `db:"ar_max_level"`
	CurrentSeason        int       `db:"current_season"`
	SeasonLevel          int       `db:"season_level"`
	SeasonExperience     int       `db:"season_experience"`
	SelectedAvatar       string    `db:"selected_avatar"`
	AvatarSkins          []byte    `db:"avatar_skins"`
	WeaponSkins          []byte    `db:"weapon_skins"`
	Emotes               []byte    `db:"emotes"`
	Settings             []byte    `db:"settings"`
	CreatedAt            time.Time `db:"created_at"`
	UpdatedAt            time.Time `db:"updated_at"`
}

func (d *DB) CreatePlayerProfile(ctx context.Context, accountID int64) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO player_profiles (account_id) VALUES ($1)
		ON CONFLICT (account_id) DO NOTHING
	`, accountID)
	return err
}

func (d *DB) GetPlayerProfile(ctx context.Context, accountID int64) (*PlayerProfile, error) {
	var profile PlayerProfile
	err := d.GetContext(ctx, &profile, `
		SELECT * FROM player_profiles WHERE account_id = $1
	`, accountID)
	if err == sql.ErrNoRows {
		return nil, nil
	}
	return &profile, err
}

func (d *DB) UpdatePlayerProfileStats(ctx context.Context, accountID int64, stats map[string]interface{}) error {
	// Build dynamic update query
	setClause := "updated_at = NOW()"
	args := []interface{}{accountID}
	argIndex := 2

	for key, value := range stats {
		setClause += fmt.Sprintf(", %s = $%d", key, argIndex)
		args = append(args, value)
		argIndex++
	}

	query := fmt.Sprintf("UPDATE player_profiles SET %s WHERE account_id = $1", setClause)
	_, err := d.ExecContext(ctx, query, args...)
	return err
}

func (d *DB) IncrementPlayerStat(ctx context.Context, accountID int64, stat string, delta int) error {
	_, err := d.ExecContext(ctx, fmt.Sprintf(`
		UPDATE player_profiles SET %s = %s + $2, updated_at = NOW() WHERE account_id = $1
	`, stat, stat), accountID, delta)
	return err
}

// ==================== Inventory Operations ====================

type InventoryItem struct {
	ID            int64     `db:"id"`
	AccountID     int64     `db:"account_id"`
	ItemID        string    `db:"item_id"`
	Quantity      int       `db:"quantity"`
	Quality       string    `db:"quality"`
	Durability    float64   `db:"durability"`
	MaxDurability float64   `db:"max_durability"`
	CustomData    []byte    `db:"custom_data"`
	AcquiredAt    time.Time `db:"acquired_at"`
	UpdatedAt     time.Time `db:"updated_at"`
}

func (d *DB) GetInventory(ctx context.Context, accountID int64) ([]InventoryItem, error) {
	var items []InventoryItem
	err := d.SelectContext(ctx, &items, `
		SELECT * FROM inventory WHERE account_id = $1 ORDER BY acquired_at DESC
	`, accountID)
	return items, err
}

func (d *DB) AddInventoryItem(ctx context.Context, accountID int64, itemID string, quantity int, quality string, durability, maxDurability float64, customData []byte) (*InventoryItem, error) {
	var item InventoryItem
	err := d.QueryRowxContext(ctx, `
		INSERT INTO inventory (account_id, item_id, quantity, quality, durability, max_durability, custom_data)
		VALUES ($1, $2, $3, $4, $5, $6, $7)
		ON CONFLICT (account_id, item_id, quality) WHERE quality != 'normal'
		DO UPDATE SET quantity = inventory.quantity + EXCLUDED.quantity, updated_at = NOW()
		RETURNING *
	`, accountID, itemID, quantity, quality, durability, maxDurability, customData).StructScan(&item)
	return &item, err
}

func (d *DB) RemoveInventoryItem(ctx context.Context, accountID int64, itemID string, quantity int) error {
	_, err := d.ExecContext(ctx, `
		UPDATE inventory 
		SET quantity = quantity - $3, updated_at = NOW()
		WHERE account_id = $1 AND item_id = $2 AND quantity >= $3
	`, accountID, itemID, quantity)
	return err
}

func (d *DB) ConsumeInventoryItem(ctx context.Context, accountID int64, itemID string, quantity int) (bool, error) {
	result, err := d.ExecContext(ctx, `
		UPDATE inventory 
		SET quantity = quantity - $3, updated_at = NOW()
		WHERE account_id = $1 AND item_id = $2 AND quantity >= $3
	`, accountID, itemID, quantity)
	if err != nil {
		return false, err
	}
	rows, _ := result.RowsAffected()
	return rows > 0, nil
}

// ==================== Weapon Operations ====================

type Weapon struct {
	ID                int64     `db:"id"`
	AccountID         int64     `db:"account_id"`
	WeaponID          string    `db:"weapon_id"`
	Level             int       `db:"level"`
	Experience        int       `db:"experience"`
	Kills             int       `db:"kills"`
	Headshots         int       `db:"headshots"`
	ShotsFired        int       `db:"shots_fired"`
	ShotsHit          int       `db:"shots_hit"`
	MuzzleAttachment  string    `db:"muzzle_attachment"`
	OpticAttachment   string    `db:"optic_attachment"`
	GripAttachment    string    `db:"grip_attachment"`
	MagazineAttachment string    `db:"magazine_attachment"`
	StockAttachment   string    `db:"stock_attachment"`
	SkinID            string    `db:"skin_id"`
	CustomData        []byte    `db:"custom_data"`
	CreatedAt         time.Time `db:"created_at"`
	UpdatedAt         time.Time `db:"updated_at"`
}

func (d *DB) GetWeapons(ctx context.Context, accountID int64) ([]Weapon, error) {
	var weapons []Weapon
	err := d.SelectContext(ctx, &weapons, `
		SELECT * FROM weapons WHERE account_id = $1 ORDER BY created_at
	`, accountID)
	return weapons, err
}

func (d *DB) GetWeapon(ctx context.Context, accountID int64, weaponID string) (*Weapon, error) {
	var weapon Weapon
	err := d.GetContext(ctx, &weapon, `
		SELECT * FROM weapons WHERE account_id = $1 AND weapon_id = $2
	`, accountID, weaponID)
	if err == sql.ErrNoRows {
		return nil, nil
	}
	return &weapon, err
}

func (d *DB) CreateOrUpdateWeapon(ctx context.Context, accountID int64, weaponID string, updates map[string]interface{}) (*Weapon, error) {
	// Upsert weapon
	setClause := "updated_at = NOW()"
	args := []interface{}{accountID, weaponID}
	argIndex := 3

	for key, value := range updates {
		setClause += fmt.Sprintf(", %s = $%d", key, argIndex)
		args = append(args, value)
		argIndex++
	}

	query := fmt.Sprintf(`
		INSERT INTO weapons (account_id, weapon_id, %s)
		VALUES ($1, $2, %s)
		ON CONFLICT (account_id, weapon_id) DO UPDATE SET %s
		RETURNING *
	`, buildColumns(updates), buildPlaceholders(len(updates), 3), setClause)

	var weapon Weapon
	err := d.QueryRowxContext(ctx, query, args...).StructScan(&weapon)
	return &weapon, err
}

func buildColumns(updates map[string]interface{}) string {
	cols := ""
	first := true
	for key := range updates {
		if !first {
			cols += ", "
		}
		cols += key
		first = false
	}
	return cols
}

func buildPlaceholders(count, start int) string {
	ph := ""
	for i := 0; i < count; i++ {
		if i > 0 {
			ph += ", "
		}
		ph += fmt.Sprintf("$%d", start+i)
	}
	return ph
}

// ==================== Character Operations ====================

type Character struct {
	ID            int64     `db:"id"`
	AccountID     int64     `db:"account_id"`
	AvatarID      string    `db:"avatar_id"`
	Level         int       `db:"level"`
	Experience    int       `db:"experience"`
	Skill1Level   int       `db:"skill_1_level"`
	Skill2Level   int       `db:"skill_2_level"`
	Skill3Level   int       `db:"skill_3_level"`
	Skill4Level   int       `db:"skill_4_level"`
	IsUnlocked    bool      `db:"is_unlocked"`
	UnlockedAt    *time.Time `db:"unlocked_at"`
	OutfitID      string    `db:"outfit_id"`
	Emote1        string    `db:"emote_1"`
	Emote2        string    `db:"emote_2"`
	Emote3        string    `db:"emote_3"`
	BannerID      string    `db:"banner_id"`
	CustomData    []byte    `db:"custom_data"`
	CreatedAt     time.Time `db:"created_at"`
	UpdatedAt     time.Time `db:"updated_at"`
}

func (d *DB) GetCharacters(ctx context.Context, accountID int64) ([]Character, error) {
	var chars []Character
	err := d.SelectContext(ctx, &chars, `
		SELECT * FROM characters WHERE account_id = $1 ORDER BY created_at
	`, accountID)
	return chars, err
}

func (d *DB) UnlockCharacter(ctx context.Context, accountID int64, avatarID string) (*Character, error) {
	var char Character
	err := d.QueryRowxContext(ctx, `
		INSERT INTO characters (account_id, avatar_id, is_unlocked, unlocked_at)
		VALUES ($1, $2, TRUE, NOW())
		ON CONFLICT (account_id, avatar_id) DO UPDATE SET is_unlocked = TRUE, unlocked_at = NOW()
		RETURNING *
	`, accountID, avatarID).StructScan(&char)
	return &char, err
}

func (d *DB) UpgradeCharacterSkill(ctx context.Context, accountID int64, avatarID string, skillNum int, newLevel int) error {
	col := fmt.Sprintf("skill_%d_level", skillNum)
	_, err := d.ExecContext(ctx, fmt.Sprintf(`
		UPDATE characters SET %s = $3, updated_at = NOW() WHERE account_id = $1 AND avatar_id = $2
	`, col), accountID, avatarID, newLevel)
	return err
}

// ==================== Match History ====================

type MatchHistory struct {
	ID            int64     `db:"id"`
	MatchID       string    `db:"match_id"`
	GameMode      string    `db:"game_mode"`
	MapID         string    `db:"map_id"`
	StartedAt     time.Time `db:"started_at"`
	EndedAt       *time.Time `db:"ended_at"`
	DurationSec   int       `db:"duration_seconds"`
	WinningTeamID *int64    `db:"winning_team_id"`
	Teams         []byte    `db:"teams"`
	Players       []byte    `db:"players"`
	CustomData    []byte    `db:"custom_data"`
}

func (d *DB) CreateMatchHistory(ctx context.Context, match *MatchHistory) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO match_history (match_id, game_mode, map_id, started_at, ended_at, duration_seconds, winning_team_id, teams, players, custom_data)
		VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
	`, match.MatchID, match.GameMode, match.MapID, match.StartedAt, match.EndedAt, match.DurationSec, match.WinningTeamID, match.Teams, match.Players, match.CustomData)
	return err
}

func (d *DB) GetMatchHistory(ctx context.Context, accountID int64, limit, offset int) ([]MatchHistory, error) {
	var matches []MatchHistory
	err := d.SelectContext(ctx, &matches, `
		SELECT mh.* FROM match_history mh
		JOIN player_match_stats pms ON mh.id = pms.match_history_id
		WHERE pms.account_id = $1
		ORDER BY mh.started_at DESC
		LIMIT $2 OFFSET $3
	`, accountID, limit, offset)
	return matches, err
}

// ==================== Player Match Stats ====================

type PlayerMatchStat struct {
	ID               int64     `db:"id"`
	MatchHistoryID   int64     `db:"match_history_id"`
	AccountID        int64     `db:"account_id"`
	TeamID           int64     `db:"team_id"`
	TeamIndex        int       `db:"team_index"`
	Kills            int       `db:"kills"`
	Deaths           int       `db:"deaths"`
	Assists          int       `db:"assists"`
	Score            int       `db:"score"`
	DamageDealt      int       `db:"damage_dealt"`
	DamageTaken      int       `db:"damage_taken"`
	DistanceTraveled float64   `db:"distance_traveled"`
	TimeAliveSec     int       `db:"time_alive_seconds"`
	Placement        *int      `db:"placement"`
	MVP              bool      `db:"mvp"`
	CustomData       []byte    `db:"custom_data"`
}

func (d *DB) CreatePlayerMatchStats(ctx context.Context, stats *PlayerMatchStat) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO player_match_stats (match_history_id, account_id, team_id, team_index, kills, deaths, assists, score, damage_dealt, damage_taken, distance_traveled, time_alive_seconds, placement, mvp, custom_data)
		VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
	`, stats.MatchHistoryID, stats.AccountID, stats.TeamID, stats.TeamIndex, stats.Kills, stats.Deaths, stats.Assists, stats.Score, stats.DamageDealt, stats.DamageTaken, stats.DistanceTraveled, stats.TimeAliveSec, stats.Placement, stats.MVP, stats.CustomData)
	return err
}

// ==================== Leaderboards ====================

type LeaderboardEntry struct {
	ID             int64     `db:"id"`
	LeaderboardType string   `db:"leaderboard_type"`
	Season         int       `db:"season"`
	AccountID      int64     `db:"account_id"`
	Rank           int       `db:"rank"`
	Score          int64     `db:"score"`
	PreviousRank   *int      `db:"previous_rank"`
	UpdatedAt      time.Time `db:"updated_at"`
}

func (d *DB) GetLeaderboard(ctx context.Context, leaderboardType string, season int, limit int) ([]LeaderboardEntry, error) {
	var entries []LeaderboardEntry
	err := d.SelectContext(ctx, &entries, `
		SELECT * FROM leaderboards WHERE leaderboard_type = $1 AND season = $2 ORDER BY rank LIMIT $3
	`, leaderboardType, season, limit)
	return entries, err
}

func (d *DB) UpdateLeaderboardEntry(ctx context.Context, leaderboardType string, season int, accountID int64, rank int, score int64) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO leaderboards (leaderboard_type, season, account_id, rank, score, previous_rank)
		VALUES ($1, $2, $3, $4, $5, (SELECT rank FROM leaderboards WHERE leaderboard_type = $1 AND season = $2 AND account_id = $3))
		ON CONFLICT (leaderboard_type, season, account_id) DO UPDATE SET rank = $4, score = $5, previous_rank = leaderboards.rank, updated_at = NOW()
	`, leaderboardType, season, accountID, rank, score)
	return err
}

// ==================== Friends ====================

type Friend struct {
	ID        int64     `db:"id"`
	AccountID int64     `db:"account_id"`
	FriendID  int64     `db:"friend_id"`
	Status    string    `db:"status"`
	CreatedAt time.Time `db:"created_at"`
	UpdatedAt time.Time `db:"updated_at"`
}

func (d *DB) GetFriends(ctx context.Context, accountID int64) ([]Friend, error) {
	var friends []Friend
	err := d.SelectContext(ctx, &friends, `
		SELECT f.*, a.username, a.display_name, a.avatar_id, a.level
		FROM friends f
		JOIN accounts a ON a.id = f.friend_id
		WHERE f.account_id = $1 AND f.status = 'accepted'
	`, accountID)
	return friends, err
}

func (d *DB) AddFriend(ctx context.Context, accountID, friendID int64) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO friends (account_id, friend_id, status)
		VALUES ($1, $2, 'pending')
		ON CONFLICT (account_id, friend_id) DO NOTHING
	`, accountID, friendID)
	return err
}

func (d *DB) AcceptFriend(ctx context.Context, accountID, friendID int64) error {
	tx, err := d.BeginTxx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()

	_, err = tx.ExecContext(ctx, `
		UPDATE friends SET status = 'accepted', updated_at = NOW() WHERE account_id = $1 AND friend_id = $2
	`, accountID, friendID)
	if err != nil {
		return err
	}

	_, err = tx.ExecContext(ctx, `
		INSERT INTO friends (account_id, friend_id, status)
		VALUES ($1, $2, 'accepted')
		ON CONFLICT (account_id, friend_id) DO UPDATE SET status = 'accepted', updated_at = NOW()
	`, friendID, accountID)
	if err != nil {
		return err
	}

	return tx.Commit()
}

func (d *DB) RemoveFriend(ctx context.Context, accountID, friendID int64) error {
	_, err := d.ExecContext(ctx, `
		DELETE FROM friends WHERE (account_id = $1 AND friend_id = $2) OR (account_id = $2 AND friend_id = $1)
	`, accountID, friendID)
	return err
}

func (d *DB) BlockFriend(ctx context.Context, accountID, friendID int64) error {
	_, err := d.ExecContext(ctx, `
		UPDATE friends SET status = 'blocked', updated_at = NOW() WHERE account_id = $1 AND friend_id = $2
	`, accountID, friendID)
	return err
}

// ==================== Transactions ====================

type Transaction struct {
	ID              int64     `db:"id"`
	AccountID       int64     `db:"account_id"`
	TransactionType string    `db:"transaction_type"`
	CurrencyType    string    `db:"currency_type"`
	Amount          int       `db:"amount"`
	BalanceBefore   int       `db:"balance_before"`
	BalanceAfter    int       `db:"balance_after"`
	ReferenceID     string    `db:"reference_id"`
	Description     string    `db:"description"`
	Metadata        []byte    `db:"metadata"`
	CreatedAt       time.Time `db:"created_at"`
}

func (d *DB) RecordTransaction(ctx context.Context, tx *Transaction) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO transactions (account_id, transaction_type, currency_type, amount, balance_before, balance_after, reference_id, description, metadata)
		VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
	`, tx.AccountID, tx.TransactionType, tx.CurrencyType, tx.Amount, tx.BalanceBefore, tx.BalanceAfter, tx.ReferenceID, tx.Description, tx.Metadata)
	return err
}

func (d *DB) GetTransactions(ctx context.Context, accountID int64, limit, offset int) ([]Transaction, error) {
	var txs []Transaction
	err := d.SelectContext(ctx, &txs, `
		SELECT * FROM transactions WHERE account_id = $1 ORDER BY created_at DESC LIMIT $2 OFFSET $3
	`, accountID, limit, offset)
	return txs, err
}

// ==================== Missions ====================

type Mission struct {
	ID          int64     `db:"id"`
	MissionID   string    `db:"mission_id"`
	Name        string    `db:"name"`
	Description string    `db:"description"`
	MissionType string    `db:"mission_type"`
	Category    string    `db:"category"`
	Requirements []byte   `db:"requirements"`
	Rewards     []byte    `db:"rewards"`
	StartAt     *time.Time `db:"start_at"`
	EndAt       *time.Time `db:"end_at"`
	IsActive    bool      `db:"is_active"`
	IsRepeatable bool     `db:"is_repeatable"`
	CustomData  []byte    `db:"custom_data"`
}

func (d *DB) GetActiveMissions(ctx context.Context, missionType string, now time.Time) ([]Mission, error) {
	var missions []Mission
	err := d.SelectContext(ctx, &missions, `
		SELECT * FROM missions 
		WHERE is_active = TRUE 
		AND ($1 = '' OR mission_type = $1)
		AND (start_at IS NULL OR start_at <= $2)
		AND (end_at IS NULL OR end_at >= $2)
	`, missionType, now)
	return missions, err
}

type PlayerMission struct {
	ID           int64     `db:"id"`
	AccountID    int64     `db:"account_id"`
	MissionID    string    `db:"mission_id"`
	Progress     []byte    `db:"progress"`
	Status       string    `db:"status"`
	CompletedAt  *time.Time `db:"completed_at"`
	ClaimedAt    *time.Time `db:"claimed_at"`
	ExpiresAt    *time.Time `db:"expires_at"`
	CreatedAt    time.Time `db:"created_at"`
	UpdatedAt    time.Time `db:"updated_at"`
}

func (d *DB) GetPlayerMissions(ctx context.Context, accountID int64) ([]PlayerMission, error) {
	var missions []PlayerMission
	err := d.SelectContext(ctx, &missions, `
		SELECT pm.*, m.name, m.description, m.rewards, m.mission_type
		FROM player_missions pm
		JOIN missions m ON pm.mission_id = m.mission_id
		WHERE pm.account_id = $1 AND pm.status != 'expired'
		ORDER BY pm.created_at DESC
	`, accountID)
	return missions, err
}

func (d *DB) StartPlayerMission(ctx context.Context, accountID int64, missionID string, expiresAt *time.Time) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO player_missions (account_id, mission_id, status, expires_at)
		VALUES ($1, $2, 'in_progress', $3)
		ON CONFLICT (account_id, mission_id) DO UPDATE SET status = 'in_progress', expires_at = $3, updated_at = NOW()
	`, accountID, missionID, expiresAt)
	return err
}

func (d *DB) UpdatePlayerMissionProgress(ctx context.Context, accountID int64, missionID string, progress []byte) error {
	_, err := d.ExecContext(ctx, `
		UPDATE player_missions SET progress = $3, updated_at = NOW() WHERE account_id = $1 AND mission_id = $2
	`, accountID, missionID, progress)
	return err
}

func (d *DB) CompletePlayerMission(ctx context.Context, accountID int64, missionID string) error {
	now := time.Now()
	_, err := d.ExecContext(ctx, `
		UPDATE player_missions SET status = 'completed', completed_at = $3, updated_at = $3 WHERE account_id = $1 AND mission_id = $2
	`, accountID, missionID, now)
	return err
}

func (d *DB) ClaimPlayerMission(ctx context.Context, accountID int64, missionID string) error {
	now := time.Now()
	_, err := d.ExecContext(ctx, `
		UPDATE player_missions SET status = 'claimed', claimed_at = $3, updated_at = $3 WHERE account_id = $1 AND mission_id = $2
	`, accountID, missionID, now)
	return err
}

// ==================== Audit Log ====================

type AuditLog struct {
	ID        int64     `db:"id"`
	AccountID *int64    `db:"account_id"`
	Action    string    `db:"action"`
	EntityType string   `db:"entity_type"`
	EntityID  string    `db:"entity_id"`
	OldData   []byte    `db:"old_data"`
	NewData   []byte    `db:"new_data"`
	IPAddress string    `db:"ip_address"`
	UserAgent string    `db:"user_agent"`
	CreatedAt time.Time `db:"created_at"`
}

func (d *DB) LogAudit(ctx context.Context, log *AuditLog) error {
	_, err := d.ExecContext(ctx, `
		INSERT INTO audit_log (account_id, action, entity_type, entity_id, old_data, new_data, ip_address, user_agent)
		VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
	`, log.AccountID, log.Action, log.EntityType, log.EntityID, log.OldData, log.NewData, log.IPAddress, log.UserAgent)
	return err
}