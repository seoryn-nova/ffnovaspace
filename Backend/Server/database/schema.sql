-- FFNOVA 1.62.2 Database Schema
-- PostgreSQL 13+

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Accounts table
CREATE TABLE IF NOT EXISTS accounts (
    id BIGSERIAL PRIMARY KEY,
    uuid UUID NOT NULL DEFAULT uuid_generate_v4() UNIQUE,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(255) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(50),
    avatar_id VARCHAR(50) DEFAULT 'avatar_kelly',
    level INT DEFAULT 1,
    experience BIGINT DEFAULT 0,
    currency_gold INT DEFAULT 0,
    currency_diamond INT DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMPTZ,
    is_banned BOOLEAN DEFAULT FALSE,
    ban_reason TEXT,
    ban_expires_at TIMESTAMPTZ
);

CREATE INDEX idx_accounts_username ON accounts(username);
CREATE INDEX idx_accounts_email ON accounts(email);
CREATE INDEX idx_accounts_uuid ON accounts(uuid);

-- Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    id VARCHAR(64) PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    last_activity_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_sessions_account_id ON sessions(account_id);
CREATE INDEX idx_sessions_expires_at ON sessions(expires_at);

-- Player profiles
CREATE TABLE IF NOT EXISTS player_profiles (
    account_id BIGINT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
    -- Statistics
    total_matches INT DEFAULT 0,
    total_wins INT DEFAULT 0,
    total_kills INT DEFAULT 0,
    total_deaths INT DEFAULT 0,
    total_assists INT DEFAULT 0,
    total_damage_dealt BIGINT DEFAULT 0,
    total_distance_traveled FLOAT DEFAULT 0,
    playtime_seconds BIGINT DEFAULT 0,
    -- Battle Royale stats
    br_matches INT DEFAULT 0,
    br_wins INT DEFAULT 0,
    br_top10 INT DEFAULT 0,
    br_kills INT DEFAULT 0,
    -- TDM stats
    tdm_matches INT DEFAULT 0,
    tdm_wins INT DEFAULT 0,
    tdm_kills INT DEFAULT 0,
    -- Control stats
    control_matches INT DEFAULT 0,
    control_wins INT DEFAULT 0,
    control_captures INT DEFAULT 0,
    -- Arms Race stats
    ar_matches INT DEFAULT 0,
    ar_wins INT DEFAULT 0,
    ar_max_level INT DEFAULT 0,
    -- Season data
    current_season INT DEFAULT 1,
    season_level INT DEFAULT 1,
    season_experience INT DEFAULT 0,
    -- Customization
    selected_avatar VARCHAR(50) DEFAULT 'avatar_kelly',
    avatar_skins JSONB DEFAULT '[]',
    weapon_skins JSONB DEFAULT '[]',
    emotes JSONB DEFAULT '[]',
    -- Settings
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Inventory
CREATE TABLE IF NOT EXISTS inventory (
    id BIGSERIAL PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    item_id VARCHAR(100) NOT NULL,
    quantity INT DEFAULT 1,
    quality VARCHAR(20) DEFAULT 'normal',
    durability FLOAT DEFAULT 100,
    max_durability FLOAT DEFAULT 100,
    custom_data JSONB DEFAULT '{}',
    acquired_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_inventory_account_id ON inventory(account_id);
CREATE INDEX idx_inventory_item_id ON inventory(item_id);
CREATE UNIQUE INDEX idx_inventory_unique ON inventory(account_id, item_id, quality) WHERE quality != 'normal';

-- Weapons
CREATE TABLE IF NOT EXISTS weapons (
    id BIGSERIAL PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    weapon_id VARCHAR(100) NOT NULL,
    level INT DEFAULT 1,
    experience INT DEFAULT 0,
    kills INT DEFAULT 0,
    headshots INT DEFAULT 0,
    shots_fired INT DEFAULT 0,
    shots_hit INT DEFAULT 0,
    -- Attachments
    muzzle_attachment VARCHAR(100),
    optic_attachment VARCHAR(100),
    grip_attachment VARCHAR(100),
    magazine_attachment VARCHAR(100),
    stock_attachment VARCHAR(100),
    -- Skins
    skin_id VARCHAR(100),
    -- Custom data
    custom_data JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_weapons_account_id ON weapons(account_id);
CREATE UNIQUE INDEX idx_weapons_unique ON weapons(account_id, weapon_id);

-- Characters/Avatars
CREATE TABLE IF NOT EXISTS characters (
    id BIGSERIAL PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    avatar_id VARCHAR(50) NOT NULL,
    level INT DEFAULT 1,
    experience INT DEFAULT 0,
    -- Skills
    skill_1_level INT DEFAULT 1,
    skill_2_level INT DEFAULT 0,
    skill_3_level INT DEFAULT 0,
    skill_4_level INT DEFAULT 0,
    -- Unlock status
    is_unlocked BOOLEAN DEFAULT FALSE,
    unlocked_at TIMESTAMPTZ,
    -- Customization
    outfit_id VARCHAR(50),
    emote_1 VARCHAR(50),
    emote_2 VARCHAR(50),
    emote_3 VARCHAR(50),
    banner_id VARCHAR(50),
    custom_data JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_characters_account_id ON characters(account_id);
CREATE UNIQUE INDEX idx_characters_unique ON characters(account_id, avatar_id);

-- Match history
CREATE TABLE IF NOT EXISTS match_history (
    id BIGSERIAL PRIMARY KEY,
    match_id VARCHAR(64) NOT NULL UNIQUE,
    game_mode VARCHAR(50) NOT NULL,
    map_id VARCHAR(50) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    ended_at TIMESTAMPTZ,
    duration_seconds INT,
    winning_team_id BIGINT,
    teams JSONB NOT NULL,
    players JSONB NOT NULL,
    custom_data JSONB DEFAULT '{}'
);

CREATE INDEX idx_match_history_started_at ON match_history(started_at DESC);
CREATE INDEX idx_match_history_game_mode ON match_history(game_mode);
CREATE INDEX idx_match_history_map_id ON match_history(map_id);

-- Player match stats (for detailed queries)
CREATE TABLE IF NOT EXISTS player_match_stats (
    id BIGSERIAL PRIMARY KEY,
    match_history_id BIGINT NOT NULL REFERENCES match_history(id) ON DELETE CASCADE,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    team_id BIGINT,
    team_index INT,
    kills INT DEFAULT 0,
    deaths INT DEFAULT 0,
    assists INT DEFAULT 0,
    score INT DEFAULT 0,
    damage_dealt INT DEFAULT 0,
    damage_taken INT DEFAULT 0,
    distance_traveled FLOAT DEFAULT 0,
    time_alive_seconds INT DEFAULT 0,
    placement INT, -- For Battle Royale
    mvp BOOLEAN DEFAULT FALSE,
    custom_data JSONB DEFAULT '{}'
);

CREATE INDEX idx_player_match_stats_account_id ON player_match_stats(account_id);
CREATE INDEX idx_player_match_stats_match_history_id ON player_match_stats(match_history_id);

-- Leaderboards
CREATE TABLE IF NOT EXISTS leaderboards (
    id BIGSERIAL PRIMARY KEY,
    leaderboard_type VARCHAR(50) NOT NULL, -- 'br_rating', 'tdm_rating', 'level', 'kills', etc.
    season INT DEFAULT 1,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    rank INT NOT NULL,
    score BIGINT NOT NULL,
    previous_rank INT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_leaderboards_unique ON leaderboards(leaderboard_type, season, account_id);
CREATE INDEX idx_leaderboards_rank ON leaderboards(leaderboard_type, season, rank);

-- Friends
CREATE TABLE IF NOT EXISTS friends (
    id BIGSERIAL PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    friend_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'accepted', 'blocked'
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_friends_unique ON friends(account_id, friend_id);
CREATE INDEX idx_friends_account_id ON friends(account_id);
CREATE INDEX idx_friends_status ON friends(status);

-- Clan/Guild
CREATE TABLE IF NOT EXISTS clans (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    tag VARCHAR(10) NOT NULL UNIQUE,
    description TEXT,
    owner_id BIGINT NOT NULL REFERENCES accounts(id),
    level INT DEFAULT 1,
    experience BIGINT DEFAULT 0,
    member_count INT DEFAULT 1,
    max_members INT DEFAULT 50,
    is_public BOOLEAN DEFAULT TRUE,
    required_level INT DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS clan_members (
    id BIGSERIAL PRIMARY KEY,
    clan_id BIGINT NOT NULL REFERENCES clans(id) ON DELETE CASCADE,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    role VARCHAR(20) DEFAULT 'member', -- 'owner', 'officer', 'member'
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    contribution BIGINT DEFAULT 0,
    weekly_contribution BIGINT DEFAULT 0
);

CREATE UNIQUE INDEX idx_clan_members_unique ON clan_members(clan_id, account_id);
CREATE INDEX idx_clan_members_account_id ON clan_members(account_id);

-- Mail/Messages
CREATE TABLE IF NOT EXISTS mail (
    id BIGSERIAL PRIMARY KEY,
    sender_id BIGINT REFERENCES accounts(id) ON DELETE SET NULL,
    recipient_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    subject VARCHAR(100),
    body TEXT,
    mail_type VARCHAR(20) DEFAULT 'system', -- 'system', 'player', 'reward', 'clan'
    is_read BOOLEAN DEFAULT FALSE,
    has_attachment BOOLEAN DEFAULT FALSE,
    attachment_data JSONB,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mail_recipient_id ON mail(recipient_id);
CREATE INDEX idx_mail_is_read ON mail(is_read);
CREATE INDEX idx_mail_created_at ON mail(created_at DESC);

-- Transactions (for audit)
CREATE TABLE IF NOT EXISTS transactions (
    id BIGSERIAL PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    transaction_type VARCHAR(50) NOT NULL, -- 'purchase', 'reward', 'trade', 'refund', 'daily_login'
    currency_type VARCHAR(20) NOT NULL, -- 'gold', 'diamond', 'token'
    amount INT NOT NULL,
    balance_before INT NOT NULL,
    balance_after INT NOT NULL,
    reference_id VARCHAR(100), -- Match ID, Shop Item ID, etc.
    description TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_transactions_account_id ON transactions(account_id);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_created_at ON transactions(created_at DESC);

-- Shop items
CREATE TABLE IF NOT EXISTS shop_items (
    id BIGSERIAL PRIMARY KEY,
    item_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL, -- 'weapon', 'skin', 'avatar', 'emote', 'bundle', 'currency'
    subcategory VARCHAR(50),
    price_gold INT DEFAULT 0,
    price_diamond INT DEFAULT 0,
    price_token INT DEFAULT 0,
    currency_item_id VARCHAR(100), -- For token purchases
    stock INT DEFAULT -1, -- -1 = unlimited
    is_active BOOLEAN DEFAULT TRUE,
    is_limited BOOLEAN DEFAULT FALSE,
    sale_start_at TIMESTAMPTZ,
    sale_end_at TIMESTAMPTZ,
    discount_percent INT DEFAULT 0,
    tags JSONB DEFAULT '[]',
    custom_data JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Missions/Quests
CREATE TABLE IF NOT EXISTS missions (
    id BIGSERIAL PRIMARY KEY,
    mission_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    mission_type VARCHAR(50) NOT NULL, -- 'daily', 'weekly', 'seasonal', 'event', 'achievement'
    category VARCHAR(50), -- 'combat', 'survival', 'social', 'progression'
    requirements JSONB NOT NULL, -- { "type": "kills", "target": 10, "weapon": "ak47" }
    rewards JSONB NOT NULL, -- { "gold": 100, "experience": 500, "items": [...] }
    start_at TIMESTAMPTZ,
    end_at TIMESTAMPTZ,
    is_active BOOLEAN DEFAULT TRUE,
    is_repeatable BOOLEAN DEFAULT FALSE,
    custom_data JSONB DEFAULT '{}'
);

-- Player mission progress
CREATE TABLE IF NOT EXISTS player_missions (
    id BIGSERIAL PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    mission_id VARCHAR(100) NOT NULL REFERENCES missions(mission_id) ON DELETE CASCADE,
    progress JSONB DEFAULT '{}', -- { "kills": 5, "matches": 2 }
    status VARCHAR(20) DEFAULT 'in_progress', -- 'in_progress', 'completed', 'claimed', 'expired'
    completed_at TIMESTAMPTZ,
    claimed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_player_missions_unique ON player_missions(account_id, mission_id);
CREATE INDEX idx_player_missions_status ON player_missions(status);
CREATE INDEX idx_player_missions_expires_at ON player_missions(expires_at);

-- Events
CREATE TABLE IF NOT EXISTS events (
    id BIGSERIAL PRIMARY KEY,
    event_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    event_type VARCHAR(50) NOT NULL, -- 'seasonal', 'holiday', 'tournament', 'community'
    start_at TIMESTAMPTZ NOT NULL,
    end_at TIMESTAMPTZ NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    config JSONB DEFAULT '{}',
    rewards JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Audit log
CREATE TABLE IF NOT EXISTS audit_log (
    id BIGSERIAL PRIMARY KEY,
    account_id BIGINT REFERENCES accounts(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50),
    entity_id VARCHAR(100),
    old_data JSONB,
    new_data JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_log_account_id ON audit_log(account_id);
CREATE INDEX idx_audit_log_action ON audit_log(action);
CREATE INDEX idx_audit_log_created_at ON audit_log(created_at DESC);

-- Updated trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply updated_at triggers
CREATE TRIGGER update_accounts_updated_at BEFORE UPDATE ON accounts FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_player_profiles_updated_at BEFORE UPDATE ON player_profiles FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_inventory_updated_at BEFORE UPDATE ON inventory FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_weapons_updated_at BEFORE UPDATE ON weapons FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_characters_updated_at BEFORE UPDATE ON characters FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_clans_updated_at BEFORE UPDATE ON clans FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_shop_items_updated_at BEFORE UPDATE ON shop_items FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_player_missions_updated_at BEFORE UPDATE ON player_missions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();