// 看板活数据（卡 20261217-04）：运行时直取 8892 /api/board，与 board.json/board.db 同源同一聚合口。
// 构建期快照（data/live.json，gen-live.mjs 生成）只作服务不可达时的兜底，页面上明示来源。
import {useEffect, useState} from 'react';
import snapshot from './data/live.json';

export const BOARD_API = 'http://127.0.0.1:8892/api/board';
export const BOARD_LIVE_URL = 'http://127.0.0.1:8791/';

export interface LiveCard {uid: string; no: string; title: string; owner: string; persona: string; milestone: string; labels: string; stage: string; updated: string; url: string; why: string; open: boolean}
export interface LiveLane {key: string; label: string; count: number; cards: LiveCard[]}
export interface LiveBoard {
  ok: boolean; source: string; configSource: string; degraded: string;
  total: number; openTotal: number; closedTotal: number;
  lanes: LiveLane[]; offLanes: LiveLane[];
}

function compactCard(card: any): LiveCard {
  // off_lanes 的卡是 ISO 时间（2026-12-18T06:25:24Z），主线卡是 "2026-12-16 15:41"，统一成后者展示。
  const rawUpdated: string = card.updated_at ?? '';
  const updated = rawUpdated.includes('T') ? rawUpdated.slice(0, 16).replace('T', ' ') : rawUpdated;
  return {
    uid: card.uid ?? '', no: card.no ?? '', title: card.title ?? '', owner: card.owner ?? '',
    persona: card.persona ?? '', milestone: card.milestone ?? '',
    labels: Array.isArray(card.labels) ? card.labels.join(',') : card.labels ?? '',
    stage: card.stage_label ?? '', updated,
    url: card.url ?? '', why: card.why ?? '', open: !!card.open,
  };
}
function compactLane(lane: any): LiveLane {
  const cards = (lane.cards ?? []).map(compactCard);
  return {key: lane.key ?? '', label: lane.label ?? '', count: lane.count ?? cards.length, cards};
}
export function compactBoard(payload: any): LiveBoard {
  const snap = payload?.snapshot ?? {};
  return {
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
}

export type LiveOrigin = 'runtime' | 'snapshot';
export interface LiveBoardState {
  live: LiveBoard;
  origin: LiveOrigin;
  error: string;
  refetch: () => void;
}
export function useLiveBoard(): LiveBoardState {
  const [nonce, setNonce] = useState(0);
  const [state, setState] = useState<{live: LiveBoard; origin: LiveOrigin; error: string}>({
    live: snapshot as LiveBoard, origin: 'snapshot', error: '',
  });
  useEffect(() => {
    let alive = true;
    fetch(BOARD_API, {cache: 'no-store'})
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((payload) => {
        if (alive) setState({live: compactBoard(payload), origin: 'runtime', error: ''});
      })
      .catch((e) => {
        if (alive) setState((s) => ({...s, error: String(e?.message ?? e)}));
      });
    return () => { alive = false; };
  }, [nonce]);
  return {...state, refetch: () => setNonce((n) => n + 1)};
}
