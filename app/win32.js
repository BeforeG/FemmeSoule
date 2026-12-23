'use strict';
// 直接调 Win32 读前台窗口信息（不依赖子进程，避免 Electron job 的 UI 限制）
const koffi = require('koffi');

const RECT = koffi.struct('RECT', { left: 'int32', top: 'int32', right: 'int32', bottom: 'int32' });
const MONITORINFO = koffi.struct('MONITORINFO', {
  cbSize: 'uint32',
  rcMonitor: RECT,
  rcWork: RECT,
  dwFlags: 'uint32',
});

const user32 = koffi.load('user32.dll');
const GetForegroundWindow = user32.func('intptr_t __stdcall GetForegroundWindow()');
const GetWindowRect = user32.func('bool __stdcall GetWindowRect(intptr_t hWnd, _Out_ RECT *rc)');
const GetWindowLongPtrW = user32.func('intptr_t __stdcall GetWindowLongPtrW(intptr_t hWnd, int nIndex)');
const GetWindowThreadProcessId = user32.func('uint32 __stdcall GetWindowThreadProcessId(intptr_t hWnd, _Out_ uint32 *pid)');
const GetClassNameA = user32.func('int __stdcall GetClassNameA(intptr_t hWnd, uint8_t *buf, int n)');
const MonitorFromWindow = user32.func('intptr_t __stdcall MonitorFromWindow(intptr_t hWnd, uint32 flags)');
const GetMonitorInfoW = user32.func('bool __stdcall GetMonitorInfoW(intptr_t hMon, _Inout_ MONITORINFO *mi)');
const GetAsyncKeyState = user32.func('int16 __stdcall GetAsyncKeyState(int vKey)');
const kernel32 = koffi.load('kernel32.dll');
const OpenProcess = kernel32.func('intptr_t __stdcall OpenProcess(uint32_t access, bool inherit, uint32_t pid)');
const QueryFullProcessImageNameW = kernel32.func('bool __stdcall QueryFullProcessImageNameW(intptr_t hProcess, uint32_t flags, _Out_ uint16_t *name, _Inout_ uint32_t *size)');
const CloseHandle = kernel32.func('bool __stdcall CloseHandle(intptr_t h)');
const exeBuf = Buffer.alloc(4096);
const exeSizeBuf = Buffer.alloc(4);
const EXE_MAX_CHARS = 2048;
const PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;

const SKIP_CLASS = new Set([
  'Progman', 'WorkerW', 'Shell_TrayWnd', 'Shell_SecondaryTrayWnd',
  'Windows.UI.Core.CoreWindow', 'ApplicationFrameWindow',
]);

const buf = Buffer.alloc(256);

function className(hwnd) {
  try {
    const n = GetClassNameA(hwnd, buf, 256);
    if (n <= 0) return '';
    return buf.toString('utf8', 0, n);
  } catch (e) { return ''; }
}

function snapshot() {
  try {
    const hwnd = GetForegroundWindow();
    if (hwnd == 0) return { hwnd: 0, pid: 0, cls: '', title: '', fullscreen: false };
    const pidOut = [0];
    GetWindowThreadProcessId(hwnd, pidOut);
    const cls = className(hwnd);
    const out = { hwnd: Number(hwnd), pid: pidOut[0], cls, fullscreen: false };
    if (SKIP_CLASS.has(cls)) return out;
    const rc = {};
    if (!GetWindowRect(hwnd, rc)) return out;
    const monPtr = MonitorFromWindow(hwnd, 2);
    const mi = { cbSize: 40 };
    if (!GetMonitorInfoW(monPtr, mi)) return out;
    const m = mi.rcMonitor;
    const w = rc.right - rc.left, h = rc.bottom - rc.top;
    const mw = m.right - m.left, mh = m.bottom - m.top;
    const cover = (rc.left <= m.left + 2) && (rc.top <= m.top + 2) &&
                  (w >= mw - 4) && (h >= mh - 4);
    let style = 0;
    try { style = Number(GetWindowLongPtrW(hwnd, -16)) & 0xffffffff; } catch (e) {}
    const hasCaption = (style & 0x00C00000) !== 0;
    const isPopup = (style & 0x80000000) !== 0;
    out.style = style;
    out.fullscreen = !!(cover && (!hasCaption || isPopup));
    out.rect = [rc.left, rc.top, w, h];
    out.mon = [m.left, m.top, mw, mh];
    return out;
  } catch (e) {
    return { hwnd: 0, pid: 0, cls: '', title: '', fullscreen: false, error: e.message };
  }
}

function processName(pid) {
  try {
    const p = Number(pid) || 0;
    if (!p || p === 4) return '';                   // 4 = System，OpenProcess 必然失败
    const h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, p);
    if (!h) return '';
    try {
      exeSizeBuf.writeUInt32LE(EXE_MAX_CHARS, 0);
      const ok = QueryFullProcessImageNameW(h, 0, exeBuf, exeSizeBuf);
      if (!ok) return '';
      const n = exeSizeBuf.readUInt32LE(0);
      if (!n || n > EXE_MAX_CHARS) return '';
      const full = exeBuf.toString('utf16le', 0, n * 2);
      const i = full.lastIndexOf('\\');
      return i >= 0 ? full.slice(i + 1) : full;
    } finally {
      try { CloseHandle(h); } catch (e) { }
    }
  } catch (e) { return ''; }
}

function leftDown() {
  try { return (GetAsyncKeyState(0x01) & 0x8000) !== 0; } catch (e) { return false; }
}

// 读窗口扩展样式（GWL_EXSTYLE）。用于校验 WS_EX_TRANSPARENT（鼠标穿透）是否真的生效。
function exStyle(hwnd) {
  try {
    const h = Number(hwnd) || 0;
    if (!h) return 0;
    return Number(GetWindowLongPtrW(h, -20)) & 0xffffffff;
  } catch (e) { return 0; }
}
// For terminal windows only, follow process ancestry. Never read console text,
// arguments, window titles or agent configuration.
const processSnapshot=kernel32.func('intptr_t __stdcall CreateToolhelp32Snapshot(uint32_t, uint32_t)');
const firstProcess=kernel32.func('bool __stdcall Process32FirstW(intptr_t, void *)');
const nextProcess=kernel32.func('bool __stdcall Process32NextW(intptr_t, void *)');
const agentName=name=>/^(codex|claude|dsh|gemini)(?:\.exe)?$/i.exec(name)?.[1].toLowerCase() || '';
function foregroundAgent(pid,name) {
  if (agentName(name)) return agentName(name);
  if (!/^(?:windowsterminal|openconsole|conhost|cmd|powershell|pwsh|wezterm-gui|alacritty|mintty)\.exe$/i.test(name)) return '';
  const handle=processSnapshot(2,0);
  if (Number(handle)===-1) return '';
  try {
    // PROCESSENTRY32W, accounting for the pointer-sized th32DefaultHeapID.
    const wide=process.arch!=='ia32',entry=Buffer.alloc(wide?568:556);
    entry.writeUInt32LE(entry.length);
    const parents=new Map(),agents=[];
    for (let ok=firstProcess(handle,entry);ok;ok=nextProcess(handle,entry)) {
      const child=entry.readUInt32LE(8);
      parents.set(child,entry.readUInt32LE(wide?32:24));
      const exe=entry.toString('utf16le',wide?44:36).split('\0',1)[0];
      if (agentName(exe)) agents.push([child,agentName(exe)]);
    }
    for (const [child,agent] of agents) {
      let current=child;
      for (let depth=0;current && depth<16;depth++) {
        if (current===pid) return agent;
        current=parents.get(current);
      }
    }
  } finally {CloseHandle(handle);}
  return '';
}
module.exports = { snapshot, processName, foregroundAgent, leftDown, exStyle };

