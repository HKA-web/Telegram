# Modul Telegram (Django Microservice + Node.js grammY)

Dokumentasi instalasi, konfigurasi, DDL database, dan panduan pengujian API modul **Telegram** pada project microservice ini.

---

## 1. Setup & Instalasi 1-Klik (Docker)

Pastikan **core microservice** (`../docker.sh`) sudah berjalan, dan `DATABASES.TELEGRAM` serta `telegram` pada `INSTALLED_MODULE` sudah terkonfigurasi di `../microservice.docker.yaml`.

```bash
cd telegram
chmod +x docker.sh
./docker.sh
```

Script `docker.sh` akan otomatis:
1. Memvalidasi network `microservice_net` dan image `microservice-core:latest`.
2. Membuat `telegram/.env` (default `TELEGRAM_MODE=polling`).
3. Memvalidasi koneksi `DATABASES.TELEGRAM` di `../microservice.docker.yaml` dan menjalankan [schema.sql](schema.sql).
4. Build `telegram-engine` (`node:20-alpine` + grammY), menyalakan `telegram-engine` (port `3003`) dan `worker-telegram` (auto-start sesi aktif dari DB + Huey `--queue telegram`).

### Perintah Pengelolaan
| Perintah | Fungsi |
| :--- | :--- |
| `./docker.sh` | Instalasi 1-klik (awal) atau start container (`up`) |
| `./docker.sh status` | Cek status container `telegram-engine` & `worker-telegram` |
| `./docker.sh logs [service]` | Lihat log secara live |
| `./docker.sh init-db` | Jalankan ulang validasi `DATABASES.TELEGRAM` & `schema.sql` |
| `./docker.sh up` / `down` / `restart` | Start, stop, atau restart modul telegram |
| `./docker.sh update` | Rebuild `telegram-engine` & restart service |

---

## 4. Dokumentasi & Akses Endpoint

- **Django Base URL:** `http://localhost:8008`
- **Telegram Swagger UI:** `http://localhost:3003/docs`
- **Raw OpenAPI Spec:** `http://localhost:3003/openapi.json`
- **Telegram Management REST API:** `http://localhost:8008/telegram/api/`
  - `/telegram/api/session/`
  - `/telegram/api/credential/`
  - `/telegram/api/outbox/`
  - `/telegram/api/inbox/`
  - `/telegram/api/sent/`
  - `/telegram/api/template/`
- **Telegram Engine Health Check:** `http://localhost:3003/api/health`

---

## 5. Database DDL (Schema Public & Schema Telegram)

```sql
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
```

---

## 6. Dummy Data via Django REST Framework API

Semua data contoh (`Session`, `Credential`, `Template`, dan `Outbox`) dapat dibuat langsung melalui endpoint **Django REST Framework** (tanpa raw SQL query).

* **Base URL:** `http://localhost:8008`
* **Content-Type:** `application/json`

### 6.1. Dummy Session (`POST /telegram/api/session/`)
```json
{
  "session_id": "default",
  "session_name": "Bot Utama Telegram",
  "mode": "polling",
  "status": "published",
  "premised": true,
  "server": "telegram-engine",
  "enable": true,
  "properties": {},
  "data": {}
}
```

### 6.2. Dummy Credential (`POST /telegram/api/credential/`)
`bot_token` dari `@BotFather` (`write_only`, tidak dikembalikan di response):
```json
{
  "credential_id": "CRED_DEFAULT",
  "session_id": "default",
  "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
  "status": "published",
  "enable": true
}
```

### 6.3. Dummy Template (`POST /telegram/api/template/`)
```json
{
  "template_id": "TPL_SLIP_GAJI",
  "template_name": "Template Notifikasi Slip Gaji",
  "template": "Halo <b>{{nama}}</b>, slip gaji periode <b>{{periode}}</b> sebesar Rp {{total}} telah terbit.",
  "session_id": "default",
  "status": "published",
  "enable": true
}
```

### 6.4. Dummy Outbox (`POST /telegram/api/outbox/`)
```json
{
  "outbox_id": "OUTBOX_TG_001",
  "session_id": "default",
  "outbox_for": "123456789",
  "message": "Halo! Ini adalah contoh pesan outbox Telegram.",
  "message_type": "text",
  "parse_mode": "HTML"
}
```

---

## 7. Aktivasi Sesi Bot di Engine Node.js

Saat Anda menjalankan `python manage.py runtelegram`, Django **otomatis membaca** seluruh sesi aktif di `"telegram"."session"` (`enable = TRUE`, `is_removed = FALSE`, dan `status` bukan `'STOPPED'` / `'DISCONNECTED'`) beserta tokennya dari `"public"."telegram_credential"`, lalu menyalakan semuanya secara otomatis.

Endpoint di bawah ini hanya bersifat **opsional** jika Anda ingin menyalakan sesi baru secara manual tanpa me-restart `runtelegram`:
* **Endpoint:** `POST http://localhost:3003/api/session/start`
* **Content-Type:** `application/json`

```json
{
  "session": "default",
  "token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
  "mode": "polling"
}
```
*(Untuk mode production webhook, ubah `"mode": "webhook"` dan pastikan `TELEGRAM.PUBLIC_WEBHOOK_URL` sudah diisi URL HTTPS publik).*

---

> [!NOTE]
> * Pastikan user penerima sudah pernah mengirim `/start` ke bot Anda.
> * Ganti `session_id`: `"default"` dengan ID sesi bot pengirim Anda.
> * Ganti `outbox_for`: `"123456789"` dengan `chat_id` Telegram penerima (bisa ID user pribadi atau ID grup/channel seperti `"-1001234567890"`).
> * Base URL `http://localhost:8008/telegram/api/` Method `POST`.

---

### 1. Kirim Pesan Teks Biasa / Format HTML (`text`)
```json
{
  "message": "<b>Halo!</b> Ini adalah contoh pesan teks dari bot Telegram.",
  "message_type": "text",
  "outbox_for": "123456789",
  "session_id": "default",
  "parse_mode": "HTML",
  "data": {},
  "properties": {}
}
```
* **`parse_mode`**: Opsional, mendukung `"HTML"` atau `"MarkdownV2"`.

---

### 2. Kirim Gambar (`image` / `photo`)
```json
{
  "message": "Berikut adalah contoh foto pemandangan.",
  "message_type": "image",
  "outbox_for": "123456789",
  "session_id": "default",
  "data": {
    "url": "https://picsum.photos/500/300.jpg"
  },
  "properties": {}
}
```

---

### 3. Kirim File / Dokumen (`file` atau `document`)
Mendukung pengiriman file PDF, Excel (`.xlsx`), Word (`.docx`), ZIP, dll:
```json
{
  "message": "Berikut terlampir dokumen laporan bulanan.",
  "message_type": "document",
  "outbox_for": "123456789",
  "session_id": "default",
  "data": {
    "url": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
    "filename": "Laporan_Bulanan.pdf"
  },
  "properties": {}
}
```

---

### 4. Kirim Balasan / Reply Pesan Tertentu (`reply_to`)
```json
{
  "message": "Ini adalah balasan untuk pesan Anda sebelumnya.",
  "message_type": "text",
  "outbox_for": "123456789",
  "session_id": "default",
  "data": {},
  "properties": {
    "reply_to": "42"
  }
}
```

---

### 5. Kirim Pesan dengan Tombol Inline (`reply_markup`)
Menampilkan tombol interaktif di bawah pesan Telegram (saat diklik akan memicu event `callback_query` ke `/telegram/webhook/`):
```json
{
  "message": "Silakan konfirmasi pengajuan cuti karyawan:",
  "message_type": "text",
  "outbox_for": "123456789",
  "session_id": "default",
  "data": {
    "reply_markup": {
      "inline_keyboard": [
        [
          { "text": "Setujui", "callback_data": "approve_101" },
          { "text": "Tolak", "callback_data": "reject_101" }
        ]
      ]
    }
  },
  "properties": {}
}
```

---

### 6. Pesan Terjadwal (`scheduled` & `scheduled_date`)
Pesan akan disimpan di antrean dan dikirim secara otomatis oleh worker Huey saat waktu jadwal tiba:
```json
{
  "message": "Pengingat jadwal pertemuan jam 15.00 WIB.",
  "message_type": "text",
  "outbox_for": "123456789",
  "session_id": "default",
  "scheduled": true,
  "scheduled_date": "2026-11-26T15:00:00+07:00",
  "data": {},
  "properties": {}
}
```

---

### 7. Kirim Menggunakan Template Dinamis (`template_id` + `data`)
Menggunakan template Django yang telah didaftarkan di tabel `telegram.template`:
```json
{
  "template_id": "TPL_SLIP_GAJI",
  "message_type": "text",
  "outbox_for": "123456789",
  "session_id": "default",
  "data": {
    "nama": "Budi Santoso",
    "periode": "November 2026",
    "total": "6.500.000",
    "parse_mode": "HTML"
  },
  "properties": {}
}
```


---

## Troubleshooting Telegram Module

1. **Log `microservice-telegram-grammy` error `[SESSION START ERROR] Call to 'getMe' failed! (401: Unauthorized)`**
   - `bot_token` di `public.telegram_credential` belum valid atau bukan token dari `@BotFather`. Update token via `PATCH /telegram/api/credential/<credential_id>/`, lalu restart `worker-telegram`.

2. **Outbox tersangkut dengan error `HTTPConnectionPool(host='127.0.0.1', port=3003): Connection refused`**
   - Pastikan di `microservice.docker.yaml` (folder root) konfigurasi `TELEGRAM` menggunakan format **nested YAML** (bukan `TELEGRAM.HOST`):
     ```yaml
     TELEGRAM:
       HOST: telegram-engine
       PORT: 3003
       WEBHOOK_URL: ws://microservice-web:8008/ws/telegram/webhook/
     ```
   - Setelah disimpan, jalankan `./docker.sh restart worker-telegram` di folder `telegram/`.

3. **Outbox gagal dengan error `{"error": "Session 'default' not active", "success": false}`**
   - Terjadi jika container `microservice-telegram-grammy` baru restart sehingga sesi di memori kosong, sementara `worker-telegram` belum restart untuk menjalankan `runtelegram --autoload-only`.
   - Solusi: jalankan `./docker.sh restart worker-telegram` di folder `telegram/` dan pastikan log `microservice-telegram-grammy` menampilkan `[SESSION STARTED] <session_id> ... in POLLING mode`.
