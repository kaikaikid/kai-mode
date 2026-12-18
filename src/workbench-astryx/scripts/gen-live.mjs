#!/usr/bin/env node
// 现场数据快照 -> src/data/live.json
// 来源：本机 8892 的 /api/board（看板服务聚合出的 JSON）。服务不在时保留上一份快照。
// 不写入抓取时间等易变字段，内容相同则文件字节相同，刷新守护不会空发版。
import {existsSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, '..');
const out = join(project, 'src', 'data', 'live.json');
const API = process.env.BOARD_API ?? 'http://127.0.0.1:8892/api/board';

const compactCard = (card) => ({
  uid: card.uid ?? '',
  no: card.no ?? '',
  title: card.title ?? '',
  owner: card.owner ?? '',
  persona: card.persona ?? '',
  milestone: card.milestone ?? '',
  labels: Array.isArray(card.labels) ? card.labels.join(',') : card.labels ?? '',
  stage: card.stage_label ?? '',
  updated: card.updated_at ?? '',
  url: card.url ?? '',
  why: card.why ?? '',
  open: !!card.open,
});

const compactLane = (lane) => ({
  key: lane.key ?? '',
  label: lane.label ?? '',
  count: lane.count ?? (lane.cards ?? []).length,
  cards: (lane.cards ?? []).slice(0, 200).map(compactCard),
});

try {
  const res = await fetch(API, {signal: AbortSignal.timeout(5000)});
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const payload = await res.json();
  const snap = payload.snapshot ?? {};
  const brief = {
    ok: true,
    source: snap.source ?? '',
    configSource: snap.config_source ?? '',
    degraded: [snap.meta_why, snap.cfg_why].filter(Boolean).join('；'),
    total: snap.total ?? 0,
    openTotal: snap.open_total ?? 0,
    closedTotal: snap.closed_total ?? 0,
    lanes: (snap.lanes ?? []).map(compactLane),
    offLanes: (snap.off_lanes ?? []).map(compactLane),
  };
  writeFileSync(out, JSON.stringify(brief, null, 2) + '\n', 'utf8');
  console.log(`gen-live: lanes=${brief.lanes.length} open=${brief.openTotal} -> ${out}`);
} catch (error) {
  const reason = String(error?.message ?? error);
  if (existsSync(out)) {
    console.log(`gen-live: 看板服务不可用（${reason}），保留上一份快照`);
  } else {
    writeFileSync(
      out,
      JSON.stringify({ok: false, reason, source: '', configSource: '', degraded: '', total: 0, openTotal: 0, closedTotal: 0, lanes: [], offLanes: []}, null, 2) + '\n',
      'utf8',
    );
    console.log(`gen-live: 看板服务不可用（${reason}），写入空快照`);
  }
}
