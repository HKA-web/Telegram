-- =============================================================================
-- DDL SCHEMA TELEGRAM & CREDENTIAL (PostgreSQL)
-- Database yang ditunjuk oleh konfigurasi DATABASES.TELEGRAM di microservice.yaml
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 0. Table: public.telegram_credential (Penyimpanan Kredensial Bot di Skema Public)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS "public"."telegram_credential" (
    "created" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "modified" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "is_removed" BOOLEAN NOT NULL DEFAULT FALSE,
    "read_only" BOOLEAN NOT NULL DEFAULT FALSE,
    "enable" BOOLEAN NOT NULL DEFAULT TRUE,
    "properties" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "description" TEXT NULL,
    "credential_id" VARCHAR(25) NOT NULL,
    "session_id" VARCHAR(25) NOT NULL,
    "bot_token" VARCHAR(255) NOT NULL,
    "webhook_secret" VARCHAR(255) NULL,
    "status" VARCHAR(100) NOT NULL DEFAULT 'ACTIVE',
    CONSTRAINT "telegram_credential_pkey" PRIMARY KEY ("credential_id"),
    CONSTRAINT "telegram_credential_session_id_uniq" UNIQUE ("session_id")
);

CREATE SCHEMA IF NOT EXISTS "telegram";

-- -----------------------------------------------------------------------------
-- 1. Table: telegram.session
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS "telegram"."session" (
    "created" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "modified" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "is_removed" BOOLEAN NOT NULL DEFAULT FALSE,
    "read_only" BOOLEAN NOT NULL DEFAULT FALSE,
    "enable" BOOLEAN NOT NULL DEFAULT TRUE,
    "properties" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "description" TEXT NULL,
    "session_id" VARCHAR(25) NOT NULL,
    "session_name" VARCHAR(255) NOT NULL,
    "username" VARCHAR(255) NULL,
    "mode" VARCHAR(20) NOT NULL DEFAULT 'polling',
    "data" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "status" VARCHAR(100) NOT NULL DEFAULT 'STOPPED',
    "premised" BOOLEAN NOT NULL DEFAULT TRUE,
    "server" VARCHAR(255) NULL,
    CONSTRAINT "telegram_session_pkey" PRIMARY KEY ("session_id")
);

-- -----------------------------------------------------------------------------
-- 2. Table: telegram.template
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS "telegram"."template" (
    "created" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "modified" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "is_removed" BOOLEAN NOT NULL DEFAULT FALSE,
    "read_only" BOOLEAN NOT NULL DEFAULT FALSE,
    "enable" BOOLEAN NOT NULL DEFAULT TRUE,
    "properties" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "description" TEXT NULL,
    "template_id" VARCHAR(100) NOT NULL,
    "template_name" VARCHAR(255) NOT NULL,
    "template" TEXT NOT NULL,
    "status" VARCHAR(100) NOT NULL DEFAULT 'ACTIVE',
    "session_id" VARCHAR(25) NULL,
    CONSTRAINT "telegram_template_pkey" PRIMARY KEY ("template_id"),
    CONSTRAINT "telegram_template_template_session_id_uniq" UNIQUE ("template", "session_id"),
    CONSTRAINT "telegram_template_session_id_fk"
        FOREIGN KEY ("session_id") REFERENCES "telegram"."session"("session_id") DEFERRABLE INITIALLY DEFERRED
);

-- -----------------------------------------------------------------------------
-- 3. Table: telegram.inbox
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS "telegram"."inbox" (
    "created" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "modified" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "is_removed" BOOLEAN NOT NULL DEFAULT FALSE,
    "read_only" BOOLEAN NOT NULL DEFAULT FALSE,
    "enable" BOOLEAN NOT NULL DEFAULT TRUE,
    "properties" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "description" TEXT NULL,
    "inbox_id" VARCHAR(100) NOT NULL,
    "message" TEXT NULL,
    "message_type" VARCHAR(50) NOT NULL DEFAULT 'text',
    "inbox_by" VARCHAR(100) NOT NULL,
    "inbox_date" TIMESTAMPTZ NULL DEFAULT NOW(),
    "is_processed" BOOLEAN NOT NULL DEFAULT FALSE,
    "data" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "status" VARCHAR(100) NOT NULL DEFAULT 'RECEIVED',
    "session_id" VARCHAR(25) NULL,
    CONSTRAINT "telegram_inbox_pkey" PRIMARY KEY ("inbox_id"),
    CONSTRAINT "telegram_inbox_session_id_fk"
        FOREIGN KEY ("session_id") REFERENCES "telegram"."session"("session_id") DEFERRABLE INITIALLY DEFERRED
);

-- -----------------------------------------------------------------------------
-- 4. Table: telegram.outbox
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS "telegram"."outbox" (
    "created" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "modified" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "is_removed" BOOLEAN NOT NULL DEFAULT FALSE,
    "read_only" BOOLEAN NOT NULL DEFAULT FALSE,
    "enable" BOOLEAN NOT NULL DEFAULT TRUE,
    "properties" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "description" TEXT NULL,
    "outbox_id" VARCHAR(100) NOT NULL,
    "sent_id" VARCHAR(100) NOT NULL,
    "message" TEXT NULL,
    "message_type" VARCHAR(50) NOT NULL DEFAULT 'text',
    "outbox_for" VARCHAR(100) NOT NULL,
    "prepare_date" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "retry" INTEGER NOT NULL DEFAULT 0,
    "scheduled" BOOLEAN NOT NULL DEFAULT FALSE,
    "scheduled_date" TIMESTAMPTZ NULL,
    "is_interactive" BOOLEAN NOT NULL DEFAULT FALSE,
    "is_answered" BOOLEAN NOT NULL DEFAULT FALSE,
    "answered_date" TIMESTAMPTZ NULL,
    "data" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "status" VARCHAR(100) NOT NULL DEFAULT 'QUEUED',
    "session_id" VARCHAR(25) NULL,
    "template_id" VARCHAR(100) NULL,
    CONSTRAINT "telegram_outbox_pkey" PRIMARY KEY ("outbox_id"),
    CONSTRAINT "telegram_outbox_session_id_fk"
        FOREIGN KEY ("session_id") REFERENCES "telegram"."session"("session_id") DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT "telegram_outbox_template_id_fk"
        FOREIGN KEY ("template_id") REFERENCES "telegram"."template"("template_id") DEFERRABLE INITIALLY DEFERRED
);

-- -----------------------------------------------------------------------------
-- 5. Table: telegram.sent
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS "telegram"."sent" (
    "created" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "modified" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "is_removed" BOOLEAN NOT NULL DEFAULT FALSE,
    "read_only" BOOLEAN NOT NULL DEFAULT FALSE,
    "enable" BOOLEAN NOT NULL DEFAULT TRUE,
    "properties" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "description" TEXT NULL,
    "sent_id" VARCHAR(100) NOT NULL,
    "message" TEXT NULL,
    "message_type" VARCHAR(50) NOT NULL DEFAULT 'text',
    "sent_for" VARCHAR(100) NOT NULL,
    "sent_date" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "prepare_date" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "retry" INTEGER NOT NULL DEFAULT 0,
    "scheduled" BOOLEAN NOT NULL DEFAULT FALSE,
    "scheduled_date" TIMESTAMPTZ NULL,
    "is_interactive" BOOLEAN NOT NULL DEFAULT FALSE,
    "is_answered" BOOLEAN NOT NULL DEFAULT FALSE,
    "answered_date" TIMESTAMPTZ NULL,
    "data" JSONB NOT NULL DEFAULT '{}'::jsonb,
    "status" VARCHAR(100) NOT NULL DEFAULT 'SENT',
    "session_id" VARCHAR(25) NULL,
    "template_id" VARCHAR(100) NULL,
    CONSTRAINT "telegram_sent_pkey" PRIMARY KEY ("sent_id"),
    CONSTRAINT "telegram_sent_session_id_fk"
        FOREIGN KEY ("session_id") REFERENCES "telegram"."session"("session_id") DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT "telegram_sent_template_id_fk"
        FOREIGN KEY ("template_id") REFERENCES "telegram"."template"("template_id") DEFERRABLE INITIALLY DEFERRED
);

-- -----------------------------------------------------------------------------
-- Indexes
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS "telegram_inbox_session_id_idx" ON "telegram"."inbox" ("session_id");
CREATE INDEX IF NOT EXISTS "telegram_outbox_session_id_idx" ON "telegram"."outbox" ("session_id");
CREATE INDEX IF NOT EXISTS "telegram_outbox_template_id_idx" ON "telegram"."outbox" ("template_id");
CREATE INDEX IF NOT EXISTS "telegram_sent_session_id_idx" ON "telegram"."sent" ("session_id");
CREATE INDEX IF NOT EXISTS "telegram_sent_template_id_idx" ON "telegram"."sent" ("template_id");
CREATE INDEX IF NOT EXISTS "telegram_template_session_id_idx" ON "telegram"."template" ("session_id");
