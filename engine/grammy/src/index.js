const fs = require('fs');
const path = require('path');
const express = require('express');
const swaggerUi = require('swagger-ui-express');
const WebSocket = require('ws');
const { Bot, webhookCallback, InputFile } = require('grammy');
const { autoRetry } = require('@grammyjs/auto-retry');

/**
 * Parse CLI arguments in --key=value format.
 */
function parseArgs(argv) {
    const args = {};
    for (const arg of argv.slice(2)) {
        if (arg.startsWith('--')) {
            const idx = arg.indexOf('=');
            if (idx !== -1) {
                args[arg.slice(2, idx)] = arg.slice(idx + 1);
            } else {
                args[arg.slice(2)] = true;
            }
        }
    }
    return args;
}

const args = parseArgs(process.argv);
const PORT = Number(args.port || process.env.TELEGRAM_PORT || 3003);
const DEFAULT_MODE = String(args.mode || process.env.TELEGRAM_MODE || 'polling').toLowerCase();
const DJANGO_WEBHOOK_URL = String(args['webhook.url'] || process.env.TELEGRAM_WEBHOOK_URL || 'http://127.0.0.1:8008/telegram/webhook/');
const PUBLIC_WEBHOOK_URL = String(args.publicWebhookUrl || process.env.TELEGRAM_PUBLIC_WEBHOOK_URL || '');

const app = express();
app.use(express.json({ limit: '10mb' }));

/**
 * Active bot sessions keyed by session_id.
 * Value: { bot, token, mode, username, status, webhookHandler }
 */
const sessions = new Map();

// =============================================================================
// Django Webhook Transport (WebSocket ws:// with HTTP POST fallback)
// =============================================================================
let wsClient = null;
const isWsTarget = /^wss?:\/\//i.test(DJANGO_WEBHOOK_URL);

function getHttpFallbackUrl() {
    if (!isWsTarget) return DJANGO_WEBHOOK_URL;
    try {
        const u = new URL(DJANGO_WEBHOOK_URL);
        const proto = u.protocol === 'wss:' ? 'https:' : 'http:';
        return `${proto}//${u.host}/telegram/webhook/`;
    } catch {
        return 'http://127.0.0.1:8008/telegram/webhook/';
    }
}

function connectWebSocket() {
    if (!isWsTarget) return;
    try {
        wsClient = new WebSocket(DJANGO_WEBHOOK_URL);
        wsClient.on('open', () => {
            console.log(`[WS WEBHOOK] Connected to ${DJANGO_WEBHOOK_URL}`);
        });
        wsClient.on('close', () => {
            console.warn('[WS WEBHOOK] Disconnected, reconnecting in 5s...');
            wsClient = null;
            setTimeout(connectWebSocket, 5000);
        });
        wsClient.on('error', (err) => {
            console.error(`[WS WEBHOOK ERROR] ${err.message}`);
        });
    } catch (err) {
        console.error(`[WS INIT ERROR] ${err.message}`);
        setTimeout(connectWebSocket, 5000);
    }
}

if (isWsTarget) {
    connectWebSocket();
}

/**
 * Forward incoming Telegram events to Django (via WebSocket if ws://, with HTTP POST fallback).
 */
async function forwardToDjango(event, sessionId, data) {
    if (!DJANGO_WEBHOOK_URL) return;
    const payload = JSON.stringify({ event, session: sessionId, data });

    if (isWsTarget && wsClient && wsClient.readyState === WebSocket.OPEN) {
        try {
            wsClient.send(payload);
            return;
        } catch (err) {
            console.error(`[WS SEND ERROR] ${err.message}, falling back to HTTP`);
        }
    }

    const httpUrl = getHttpFallbackUrl();
    try {
        const resp = await fetch(httpUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: payload,
        });
        if (!resp.ok) {
            console.error(`[WEBHOOK FORWARD] Django returned HTTP ${resp.status}`);
        }
    } catch (err) {
        console.error(`[WEBHOOK FORWARD ERROR] ${err.message}`);
    }
}

/**
 * Initialize and start a grammY Bot instance for a given session.
 */
async function startSession({ session, token, mode, publicWebhookUrl }) {
    if (!session || !token) {
        throw new Error('session and token are required');
    }

    // Stop existing session if already running
    if (sessions.has(session)) {
        await stopSession(session);
    }

    const activeMode = (mode || DEFAULT_MODE || 'polling').toLowerCase();
    const bot = new Bot(token);
    bot.api.config.use(autoRetry());

    // Fetch bot info to verify token
    const me = await bot.api.getMe();

    // Handle incoming messages
    bot.on('message', async (ctx) => {
        const msg = ctx.message;
        const messageType = msg.photo
            ? 'image'
            : msg.document
                ? 'document'
                : msg.voice
                    ? 'voice'
                    : 'text';

        await forwardToDjango('message', session, {
            update_id: ctx.update.update_id,
            message_id: msg.message_id,
            chat_id: String(msg.chat.id),
            chat_type: msg.chat.type,
            from: msg.from || null,
            text: msg.text || msg.caption || '',
            message_type: messageType,
            date: msg.date,
            raw: msg,
        });
    });

    // Handle inline keyboard callback queries
    bot.on('callback_query:data', async (ctx) => {
        await ctx.answerCallbackQuery().catch(() => {});
        const cb = ctx.callbackQuery;
        await forwardToDjango('callback_query', session, {
            update_id: ctx.update.update_id,
            callback_query_id: cb.id,
            chat_id: cb.message ? String(cb.message.chat.id) : String(cb.from.id),
            from: cb.from,
            text: cb.data,
            message_type: 'callback_query',
            date: Math.floor(Date.now() / 1000),
            raw: cb,
        });
    });

    bot.catch((err) => {
        console.error(`[BOT ERROR] Session ${session}:`, err.error || err.message);
    });

    let webhookHandler = null;
    if (activeMode === 'webhook') {
        const baseWebhook = (publicWebhookUrl || PUBLIC_WEBHOOK_URL).replace(/\/+$/, '');
        if (!baseWebhook) {
            throw new Error('TELEGRAM.PUBLIC_WEBHOOK_URL is required when mode is webhook');
        }
        const targetUrl = `${baseWebhook}/webhook/${encodeURIComponent(session)}`;
        webhookHandler = webhookCallback(bot, 'express');
        await bot.api.setWebhook(targetUrl, { drop_pending_updates: true });
        console.log(`[SESSION STARTED] ${session} (@${me.username}) in WEBHOOK mode -> ${targetUrl}`);
    } else {
        await bot.api.deleteWebhook({ drop_pending_updates: false }).catch(() => {});
        bot.start({ drop_pending_updates: false }).catch((err) => {
            console.error(`[POLLING STOPPED] Session ${session}:`, err.message);
        });
        console.log(`[SESSION STARTED] ${session} (@${me.username}) in POLLING mode`);
    }

    const record = {
        bot,
        token,
        mode: activeMode,
        username: me.username,
        status: 'CONNECTED',
        webhookHandler,
    };
    sessions.set(session, record);

    await forwardToDjango('connection.open', session, {
        user: { id: me.id, username: me.username, first_name: me.first_name },
        mode: activeMode,
    });

    return record;
}

/**
 * Stop a running bot session.
 */
async function stopSession(session) {
    const existing = sessions.get(session);
    if (!existing) return false;

    try {
        if (existing.mode === 'polling') {
            await existing.bot.stop();
        }
    } catch (err) {
        console.error(`[STOP ERROR] Session ${session}:`, err.message);
    }

    sessions.delete(session);
    await forwardToDjango('connection.close', session, {});
    return true;
}

/**
 * Resolve active Bot instance for a session (or first active if omitted).
 */
function getBot(session) {
    if (session && sessions.has(session)) {
        return sessions.get(session).bot;
    }
    if (!session && sessions.size > 0) {
        return sessions.values().next().value.bot;
    }
    return null;
}

// =============================================================================
// Swagger / OpenAPI Documentation
// =============================================================================

const openapiPath = path.resolve(__dirname, '../openapi.json');

app.get('/', (_req, res) => res.redirect('/docs'));

app.get('/openapi.json', (_req, res) => {
    if (fs.existsSync(openapiPath)) {
        return res.sendFile(openapiPath);
    }
    return res.status(404).json({ error: 'openapi.json not found' });
});

app.use(
    '/docs',
    swaggerUi.serve,
    (req, res, next) => {
        const doc = fs.existsSync(openapiPath)
            ? JSON.parse(fs.readFileSync(openapiPath, 'utf-8'))
            : { openapi: '3.0.0', info: { title: 'Telegram Engine', version: '1.0.0' }, paths: {} };
        swaggerUi.setup(doc)(req, res, next);
    }
);

// =============================================================================
// HTTP Endpoints
// =============================================================================

app.get('/api/health', (_req, res) => {
    const list = [];
    for (const [id, info] of sessions.entries()) {
        list.push({
            session: id,
            username: info.username,
            mode: info.mode,
            status: info.status,
        });
    }
    res.json({ status: 'ok', mode: DEFAULT_MODE, sessions: list });
});

app.post('/api/session/start', async (req, res) => {
    try {
        const record = await startSession(req.body || {});
        res.json({
            success: true,
            session: req.body.session,
            username: record.username,
            mode: record.mode,
            status: record.status,
        });
    } catch (err) {
        console.error('[SESSION START ERROR]', err.message);
        res.status(400).json({ success: false, error: err.message });
    }
});

app.post('/api/session/stop', async (req, res) => {
    const { session } = req.body || {};
    const stopped = await stopSession(session);
    res.json({ success: stopped, session });
});

// Telegram Webhook receiver per session (for production mode)
app.post('/webhook/:sessionId', async (req, res) => {
    const sessionId = req.params.sessionId;
    const record = sessions.get(sessionId);
    if (!record || !record.webhookHandler) {
        return res.status(404).json({ error: 'Session webhook not active' });
    }
    return record.webhookHandler(req, res);
});

/**
 * Build common Telegram send options (parse_mode, reply_parameters, reply_markup).
 */
function buildSendOptions(body) {
    const opts = {};
    if (body.parse_mode) {
        opts.parse_mode = body.parse_mode;
    }
    if (body.reply_to) {
        const msgId = Number(body.reply_to);
        if (!Number.isNaN(msgId)) {
            opts.reply_parameters = { message_id: msgId };
        }
    }
    if (body.reply_markup) {
        opts.reply_markup = body.reply_markup;
    }
    return opts;
}

app.post('/api/sendText', async (req, res) => {
    const { session, chatId, text } = req.body || {};
    const bot = getBot(session);
    if (!bot) {
        return res.status(404).json({ success: false, error: `Session '${session}' not active` });
    }
    try {
        const result = await bot.api.sendMessage(chatId, text || '', buildSendOptions(req.body));
        res.json({
            success: true,
            id: String(result.message_id),
            to: String(result.chat.id),
            timestamp: result.date,
            raw: result,
        });
    } catch (err) {
        console.error('[SEND TEXT ERROR]', err.message);
        res.status(500).json({ success: false, error: err.message });
    }
});

app.post('/api/sendImage', async (req, res) => {
    const { session, chatId, file, caption } = req.body || {};
    const bot = getBot(session);
    if (!bot) {
        return res.status(404).json({ success: false, error: `Session '${session}' not active` });
    }
    try {
        const source = file && file.url ? file.url : file;
        const opts = buildSendOptions(req.body);
        if (caption) opts.caption = caption;
        const result = await bot.api.sendPhoto(chatId, source, opts);
        res.json({
            success: true,
            id: String(result.message_id),
            to: String(result.chat.id),
            timestamp: result.date,
            raw: result,
        });
    } catch (err) {
        console.error('[SEND IMAGE ERROR]', err.message);
        res.status(500).json({ success: false, error: err.message });
    }
});

app.post('/api/sendFile', async (req, res) => {
    const { session, chatId, file, caption } = req.body || {};
    const bot = getBot(session);
    if (!bot) {
        return res.status(404).json({ success: false, error: `Session '${session}' not active` });
    }
    try {
        const source = file && file.url
            ? new InputFile({ url: file.url }, file.filename || 'document')
            : file;
        const opts = buildSendOptions(req.body);
        if (caption) opts.caption = caption;
        const result = await bot.api.sendDocument(chatId, source, opts);
        res.json({
            success: true,
            id: String(result.message_id),
            to: String(result.chat.id),
            timestamp: result.date,
            raw: result,
        });
    } catch (err) {
        console.error('[SEND FILE ERROR]', err.message);
        res.status(500).json({ success: false, error: err.message });
    }
});

app.listen(PORT, () => {
    console.log(`Telegram grammY Engine listening on http://127.0.0.1:${PORT} (default mode: ${DEFAULT_MODE})`);
    console.log(`Swagger Docs: http://127.0.0.1:${PORT}/docs`);
    console.log(`Django Webhook Target: ${DJANGO_WEBHOOK_URL}`);
});
