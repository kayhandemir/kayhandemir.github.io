// Hatırlatıcılar: type "18:30 Annemi ara" or "yarın 9:00 Doktor"; the next one stands large with its time and countdown, the rest as rows to tick.
const M = Modifier, P = ColorProvider;
const K = { ground: P("#FFC2E2", "#4A1738"), ink: P("#3D0F2C", "#FFFFFF"), soft: P("#774563", "#CEC0C9"), muted: P("#7D4A68", "#B6A2AF"), box: P("#FFDDEF", "#5A2C4A"), line: P("#B57E9D", "#8F6F84"), accent: P("#7A2A5C", "#FFC2E2"), onAccent: P("#FFFFFF", "#4A1738"), track: P("#DEA4C3", "#693E5A") };
const LOC = "tr-TR";
// SYSTEM
const edge = ctx => (ctx.width < 150 || ctx.height < 130 ? 16 : 20);
const say = (text, size, weight, color, m = M, more) => Text(String(text), m, { fontSize: size, fontWeight: weight, color, letterSpacing: 0, maxLines: 1, overflow: TextOverflow.Ellipsis, ...(more?.maxLines > 1 && size < 20 ? { lineHeight: size * 1.3 } : {}), ...more });
const label = (K, text, icon, m = M) => Row(m, { verticalAlignment: Alignment.CenterVertically, horizontalArrangement: Arrangement.spacedBy(6) }, icon ? Icon(icon, M.size(20), { tint: K.ink }) : null, say(text, 15, FontWeight.Normal, K.soft, M.weight(1, false)));
const heroSize = (value, room, most = 34) => [48, 34, 28].find(s => s <= most && [...String(value)].reduce((w, c) => w + (/[a-zçğıöşü .,:]/.test(c) ? 0.52 : c > '\u2E7F' ? 1 : 0.6), 0) * s <= room * 0.92) ?? 20;
const disc = (icon, says, onClick, fill, ink, m = M, size = 40, enabled = true) => FilledIconButton(m.size(size), { onClick, enabled, colors: IconButtonDefaults.filledIconButtonColors({ containerColor: fill, contentColor: ink }) }, Icon(icon, M.size(20), { bold: true, contentDescription: says }));
const tick = (done, ring, fill, mark, says) => Box((done ? M.size(22).background(fill, CircleShape) : M.size(22).border(2, ring, CircleShape)).semantics({ contentDescription: says }), { contentAlignment: Alignment.Center }, done ? Icon("check", M.size(14), { tint: mark, bold: true }) : null);
const fits = (room, pitch, ctx) => Math.max(1, Math.floor(room / (pitch * Math.min(ctx.fontScale, 1.2)) + (ctx.fontScale > 1 ? 0.15 : 0)));
const tag = (K, text, width, lit = true, size = 13) => Box(M.width(width).heightIn({ min: 30 }).background(lit ? K.accent : K.box, RoundedCornerShape(10)), { contentAlignment: Alignment.Center }, say(text, size, FontWeight.Bold, lit ? K.onAccent : K.ink));
// DATES
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const sayDay = (day, locale, options = { weekday: "short", month: "short", day: "numeric" }) => formatOf(locale, { ...options, timeZone: "UTC" }).format(new Date(day * DAY));
const daysUntil = (when, now, zone) => dayOf(when, zone) - dayOf(now, zone);
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });
// the moment of a day and clock time in the phone's zone
const minutesOf = (t, zone) => { const p = {}; for (const { type, value } of formatOf("en-US", { timeZone: zone, hour: "numeric", minute: "numeric", hourCycle: "h23" }).formatToParts(t)) p[type] = +value; return p.hour * 60 + p.minute; };
const momentOf = (day, h, m, zone) => { let t = day * DAY + (h * 60 + m) * 60000; for (let i = 0; i < 3; i++) t += ((day - dayOf(t, zone)) * 1440 + h * 60 + m - minutesOf(t, zone)) * 60000; return t; };
const clock = (t, ctx) => formatOf(LOC, { hour: "2-digit", minute: "2-digit", hour12: ctx.units?.hours === 12, timeZone: ctx.timeZone }).format(t);
const dayWord = (t, ctx, short) => { const n = daysUntil(t, ctx.now, ctx.timeZone); return n === 0 ? (short ? clock(t, ctx) : "Bugün " + clock(t, ctx)) : n === 1 ? "Yarın" + (short ? "" : " " + clock(t, ctx)) : n === -1 ? "Dün" + (short ? "" : " " + clock(t, ctx)) : sayDay(dayOf(t, ctx.timeZone), LOC, { day: "numeric", month: "short" }) + (short ? "" : " " + clock(t, ctx)); };
// "yarın 9:30 Doktor", "18.30 Su iç", "saat 7 Koşu", "Ekmek al"
const parse = (text, now, zone) => {
  let rest = " " + text.trim() + " ", day = dayOf(now, zone), named = false, h = null, m = 0;
  const lower = rest.toLocaleLowerCase(LOC);
  const dw = lower.match(/\s(bugün|yarın|öbür gün)\s/);
  if (dw) { named = true; day += dw[1] === "yarın" ? 1 : dw[1] === "öbür gün" ? 2 : 0; rest = rest.slice(0, dw.index) + " " + rest.slice(dw.index + dw[0].length); }
  const tm = rest.match(/\s(?:saat\s*)?([01]?\d|2[0-3])[:.]([0-5]\d)(?:'?[dt][ae])?\s/i) || rest.match(/\ssaat\s+([01]?\d|2[0-3])(?:'?[dt][ae])?\s/i);
  if (tm) { h = +tm[1]; m = tm[2] ? +tm[2] : 0; rest = rest.slice(0, tm.index) + " " + rest.slice(tm.index + tm[0].length); }
  const words = rest.replace(/\s+/g, " ").trim() || text.trim();
  if (h === null) return { words, due: named ? momentOf(day, 9, 0, zone) : null };
  let due = momentOf(day, h, m, zone);
  if (!named && due <= now) due = momentOf(day + 1, h, m, zone);
  return { words, due };
};
const isFull = s => s.items.length >= 100 || unescape(encodeURIComponent(JSON.stringify(s))).length > 60000;
const kept = (items, today) => items.filter(i => !i.done || i.done >= today);
const order = items => [...items].sort((a, b) => (a.due ?? 9e15) - (b.due ?? 9e15) || a.id - b.id);

widget = {
  initialState: { items: [], next: 1 },
  refreshMinutes: 360,
  actions: {
    add(ctx, a) {
      const today = dayOf(ctx.now, ctx.timeZone);
      ctx.state.items = kept(ctx.state.items, today);
      if (isFull(ctx.state)) throw new Error("Liste dolu");
      const { words, due } = parse(a.text, ctx.now, ctx.timeZone);
      ctx.state.items = [...ctx.state.items, { id: ctx.state.next++, words, due, done: 0 }];
    },
    toggle(ctx, a) {
      const today = dayOf(ctx.now, ctx.timeZone);
      ctx.state.items = kept(ctx.state.items, today).map(i => (i.id === a.id ? { ...i, done: i.done ? 0 : today } : i));
    },
    clear(ctx) { ctx.state.items = ctx.state.items.filter(i => !i.done); },
  },
  timeline(ctx) {
    const marks = order(ctx.state.items).filter(i => !i.done && i.due != null).flatMap(i => [i.due - DAY + 1000, i.due + 1000]).filter(t => t > ctx.now && t < ctx.now + 3 * DAY).sort((a, b) => a - b).slice(0, 9);
    return [...marks.map(at => ({ at, state: {} })), ...midnights(ctx.now)].sort((a, b) => a.at - b.at);
  },
  render(ctx) {
    const W = ctx.width, H = ctx.height, E = edge(ctx), now = ctx.now, today = dayOf(now, ctx.timeZone);
    const wide = ctx.size === "wide", big = ctx.size === "large", flat = H < 160, small = ctx.size === "small";
    const list = order(kept(ctx.state.items, today)), open = list.filter(i => !i.done), full = isFull(ctx.state);
    const next = open.find(i => i.due != null) ?? open[0], late = next?.due != null && next.due <= now;
    const headW = wide ? Math.max(150, Math.round(W * 0.46)) : W, room = headW - 2 * E;
    const add = disc("add", full ? "Liste dolu" : "Hatırlatıcı ekle", action("add"), K.accent, K.onAccent, M, 40, !full);
    const value = next ? next.words : list.length ? "Hepsi tamam" : "Boş liste";
    const hs = Math.min(heroSize(value, room, 28), small || flat ? 20 : 28);
    const stretch = small || (wide && H < 240), heroLines = flat ? 1 : stretch ? 6 : 3;
    const hero = say(value, hs, FontWeight.Bold, K.ink, stretch ? M.fillMaxWidth().weight(1) : M.fillMaxWidth(), { maxLines: heroLines, autoSize: TextAutoSize.StepBased({ minFontSize: 13, maxFontSize: hs }) });
    const whenText = next ? (next.due == null ? "Saatsiz" : late ? (room < 150 ? "Gecikti " + clock(next.due, ctx) : "Gecikti · " + dayWord(next.due, ctx)) : dayWord(next.due, ctx)) : list.length ? list.length + " bitti" : "Henüz yok";
    const when = say(whenText, 15, late ? FontWeight.Bold : FontWeight.Normal, late ? K.accent : K.soft, M.fillMaxWidth(), { fontFeatureSettings: "tnum", maxLines: flat ? 1 : 2 });
    const left = next?.due != null && !late && next.due - now < DAY && room >= 150;
    const count = room < 150 ? Spacer(M.height(20)) : Row(M.fillMaxWidth().height(20).alpha(left ? 1 : 0), { verticalAlignment: Alignment.CenterVertically, horizontalArrangement: Arrangement.spacedBy(4) },
      left ? Chronometer({ base: next.due, countDown: true, fontSize: 15, color: K.ink, fontWeight: FontWeight.SemiBold }) : null, say("kaldı", 15, FontWeight.Normal, K.soft));
    const clean = !open.length && list.length;
    // small shows no rows: its second disc ticks the next one off, or clears the done ones
    const second = small ? (next ? disc("check", "Tamamlandı, " + next.words.slice(0, 40), action("toggle", { id: next.id }), K.box, K.ink)
      : clean ? disc("trash", "Tamamlananları temizle", action("clear"), K.box, K.ink) : Box(M.size(40).alpha(0)))
      : clean ? disc("trash", "Tamamlananları temizle", action("clear"), K.box, K.ink) : null;
    const top = Row(M.fillMaxWidth().height(40), { verticalAlignment: Alignment.CenterVertically, horizontalArrangement: Arrangement.spacedBy(4) },
      room < 150 ? Box(M.weight(1), room < 112 && second ? null : Icon("notification", M.size(20), { tint: K.ink, contentDescription: "Hatırlatıcılar" }))
        : label(K, "Hatırlatıcılar", "notification", M.weight(1)),
      second, add);
    // rows
    const narrow = (wide ? W - headW - E : W - 2 * E) < 150, two = !narrow, tw = Math.round(58 * Math.min(ctx.fontScale, 1.3));
    const pitch = narrow ? 62 : 52;
    const row = (n, i, k) => {
      const on = !!i.done, lit = !on && i === next, overdue = !on && i.due != null && i.due <= now;
      const t = i.due == null ? null : dayWord(i.due, ctx, true);
      return Column(M.fillMaxWidth().fillParentMaxHeight(1 / k),
        Row(M.fillMaxWidth().weight(1).toggleable(on, action("toggle", { id: i.id })), { verticalAlignment: Alignment.CenterVertically, horizontalArrangement: Arrangement.spacedBy(narrow ? 8 : 10) },
          tick(on, K.soft, K.accent, K.onAccent, (on ? "Tamamlandı, " : "Açık, ") + (n + 1) + "/" + list.length),
          narrow ? Column(M.weight(1), { verticalArrangement: Arrangement.spacedBy(2) }, say(i.words, 13, FontWeight.SemiBold, on ? K.soft : K.ink, M, { maxLines: 2 }), say(t ?? "Saatsiz", 13, overdue ? FontWeight.Bold : FontWeight.Normal, overdue ? K.accent : K.soft))
            : say(i.words, 15, FontWeight.Medium, on ? K.soft : K.ink, M.weight(1), { maxLines: two ? 2 : 1, textDecoration: on ? TextDecoration.LineThrough : TextDecoration.None }),
          narrow ? null : Box(M.alpha(t ? 1 : 0), tag(K, t ?? "", tw, lit || overdue))),
        HorizontalDivider({ thickness: 1, color: K.track }));
    };
    const rows = (m, inner) => list.length
      ? LazyColumn(m, itemsIndexed(list, { key: (n, i) => i.id }, (n, i) => row(n, i, Math.min(Math.max(list.length, 1), fits(inner, pitch, ctx)))))
      : Column(m.background(K.box, RoundedCornerShape(16)).padding(12), { verticalArrangement: Arrangement.Center, horizontalAlignment: Alignment.CenterHorizontally },
        H >= 280 ? Box(M.weight(1).fillMaxWidth(), { contentAlignment: Alignment.Center },
          Column(M.fillMaxSize(), { verticalArrangement: Arrangement.SpaceBetween }, ["00", "06", "12", "18", "24"].map(h =>
            Row(M.fillMaxWidth(), { verticalAlignment: Alignment.CenterVertically, horizontalArrangement: Arrangement.spacedBy(8) }, say(h, 13, FontWeight.Normal, K.muted, M, { fontFeatureSettings: "tnum" }), HorizontalDivider(M.weight(1), { thickness: 2, color: K.track })))),
          Box(M.size(40).background(K.box, CircleShape), { contentAlignment: Alignment.Center }, Icon("notification", M.size(20), { tint: K.accent, contentDescription: "Hatırlatıcı yok" })))
          : Icon("notification", M.size(20), { tint: K.accent, contentDescription: "Hatırlatıcı yok" }));
    // today's lane, large only: the hours of today with a dot for each reminder
    const lane = () => {
      const mins = list.filter(i => i.due != null && dayOf(i.due, ctx.timeZone) === today);
      const at = (f, node) => Row(M.fillMaxWidth(), { verticalAlignment: Alignment.CenterVertically }, Spacer(M.weight(Math.max(f, 0.001))), node, Spacer(M.weight(Math.max(1 - f, 0.001))));
      return Column(M.fillMaxWidth(), { verticalArrangement: Arrangement.spacedBy(6) },
        Box(M.fillMaxWidth().height(22), { contentAlignment: Alignment.CenterStart },
          Box(M.fillMaxWidth().height(10).background(K.track, CircleShape)),
          mins.map(i => at(minutesOf(i.due, ctx.timeZone) / 1440, Box(M.size(i.done ? 12 : 18).background(i.due <= now ? K.accent : K.ink, CircleShape).border(3, K.ground, CircleShape))))),
        Row(M.fillMaxWidth(), say("00", 13, FontWeight.Normal, K.muted), Spacer(M.weight(1)), say("12", 13, FontWeight.Normal, K.muted), Spacer(M.weight(1)), say("24", 13, FontWeight.Normal, K.muted)),
        say("Bugün " + mins.length + " hatırlatıcı", 13, FontWeight.Normal, K.soft));
    };
    const root = node => MaterialTheme({ colorScheme: { primary: K.accent, onPrimary: K.onAccent } }, Surface({ color: K.ground, contentColor: K.ink }, node));
    if (flat) return root(Row(M.fillMaxSize().padding({ horizontal: E, vertical: 12 }), { verticalAlignment: Alignment.CenterVertically, horizontalArrangement: Arrangement.spacedBy(12) },
      Column(M.weight(1), { verticalArrangement: Arrangement.spacedBy(4) }, hero, when), clean ? disc("trash", "Tamamlananları temizle", action("clear"), K.box, K.ink) : null, add));
    const head = Column((wide ? M.fillMaxHeight() : M.fillMaxWidth()).width(headW).padding({ horizontal: E, top: 10, bottom: wide ? 16 : 0 }),
      top, Spacer(M.height(6)), hero, Spacer(M.height(4)), when, small ? Spacer(M.height(16)) : stretch && H < 200 ? null : [Spacer(M.height(4)), count], big && H >= 360 ? [Spacer(M.height(14)), lane()] : null);
    if (wide) return root(Row(M.fillMaxSize(), head, rows(M.weight(1).fillMaxHeight().padding({ end: E, vertical: 16 }), H - 32)));
    const headH = 16 + 40 + 8 + (hs * 1.3 * 2) + 4 + 18 + (small ? 0 : 24) + (big && H >= 360 ? 76 : 0);
    if (small) return root(Column(M.fillMaxSize(), head));
    return root(Column(M.fillMaxSize(), head, rows(M.weight(1).fillMaxWidth().padding({ horizontal: E, top: 8, bottom: 16 }), H - headH - 24)));
  },
};
