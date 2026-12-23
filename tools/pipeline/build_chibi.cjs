#!/usr/bin/env node
'use strict';
/*
 * build_chibi.cjs — Q 版绿幕动画 → 512×512 透明 VP9 WebM 烘焙管线
 *
 * 1) ffmpeg: crop=720:720:280:0, fps=24, scale=512:512:lanczos → rawvideo RGBA
 * 2) 解析式颜色解混 + Despill + 透明像素 RGB 归零 + 1px 孤立噪点清除
 * 3) ffmpeg: rawvideo RGBA → libvpx-vp9 / pix_fmt yuva420p / auto-alt-ref 0
 * 4) 生成 chibi.json、64×64 bitset 遮罩（同 build_clips.py build_mask）、96×96 缩略图、深色底 3×2 质检拼图
 *
 * 用法：node tools/pipeline/build_chibi.cjs
 * 无第三方依赖；ffmpeg/ffprobe 走本机 WinGet 路径（可用环境变量 FFMPEG/FFPROBE 覆盖）。
 */
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const ROOT = path.resolve(__dirname, '..', '..');
const ASSETS = path.join(ROOT, 'app', 'assets');
const OUT_DIR = path.join(ASSETS, 'chibi');
const THUMB_DIR = path.join(ASSETS, 'thumbs');
const TMP = path.join(ROOT, 'tools', 'tmp', 'chibi_src');

const FFMPEG = process.env.FFMPEG || 'C:\\Users\\ASUS\\AppData\\Local\\Microsoft\\WinGet\\Packages\\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-9.1-full_build\\bin\\ffmpeg.exe';
const FFPROBE = process.env.FFPROBE || 'C:\\Users\\ASUS\\AppData\\Local\\Microsoft\\WinGet\\Packages\\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-9.1-full_build\\bin\\ffprobe.exe';

const W = 512, H = 512, FPS = 24;
const GRID = 64, GRID_H = 64;
const BASELINE_Y = 450;
const SRC_DIR = 'C:\\Users\\ASUS\\Downloads\\gflow-cli';

const CLIPS = [
  { id: 'CHIBI_IDLE',  name: 'idle',  group: 'IDLE',  src: path.join(SRC_DIR, '554ba4cb-567e-4067-bd3a-ff3b08686b4d.mp4') },
  { id: 'CHIBI_HAPPY', name: 'happy', group: 'HAPPY', src: path.join(SRC_DIR, '44d489c9-6600-4a93-9a99-4b08f30e2bd9.mp4') },
  { id: 'CHIBI_WALK',  name: 'walk',  group: 'WALK',  src: path.join(SRC_DIR, 'f1d58c31-9d8d-4665-a8e4-06c12aecfc01.mp4') },
  { id: 'CHIBI_DRAG',  name: 'drag',  group: 'DRAG',  src: path.join(SRC_DIR, 'cbfaa319-4248-4f0a-b5bd-3c505abf9499.mp4') },
  { id: 'CHIBI_WORK',  name: 'work',  group: 'WORK',  src: path.join(SRC_DIR, 'b9f5f091-bd23-4e90-81a1-70820163e0ff.mp4') },
  { id: 'CHIBI_SLEEP', name: 'sleep', group: 'SLEEP', src: path.join(SRC_DIR, 'c69cc06e-c029-4941-9cce-cdc1a428b43b.mp4') },
];

function run(bin, args, label) {
  const r = spawnSync(bin, args, { stdio: ['ignore', 'inherit', 'inherit'] });
  if (r.error) throw new Error(label + ': ' + r.error.message);
  if (r.status !== 0) throw new Error(label + ': exit ' + r.status);
}

function probe(file) {
  // 沙箱下 Node 不能给子进程开管道，改让 ffprobe 直接写临时文件
  const outFile = path.join(TMP, '_probe.txt');
  const fd = fs.openSync(outFile, 'w');
  let r;
  try {
    r = spawnSync(FFPROBE, ['-v', 'error', '-select_streams', 'v:0',
      '-show_entries', 'stream=codec_name,width,height,r_frame_rate,pix_fmt:stream_tags=alpha_mode:format=duration',
      '-of', 'default=noprint_wrappers=1', file], { stdio: ['ignore', fd, 'inherit'] });
  } finally {
    fs.closeSync(fd);
  }
  if (r.status !== 0) throw new Error('ffprobe failed: ' + (r.error ? r.error.message : 'exit ' + r.status));
  const text = fs.readFileSync(outFile, 'utf8');
  fs.rmSync(outFile, { force: true });
  const out = {};
  for (const line of text.trim().split(/\r?\n/)) {
    const i = line.indexOf('=');
    if (i > 0) {
      let k = line.slice(0, i);
      if (k.startsWith('TAG:')) k = k.slice(4);
      out[k] = line.slice(i + 1);
    }
  }
  return out;
}

/** 每帧四角 16×16 的平均 RGB；返回 {G, ex}，ex = G_bg - max(R_bg,B_bg) 即纯绿背景的绿超量。 */
function estimateBg(buf, frameBase) {
  let sumR = 0, sumG = 0, sumB = 0, n = 0;
  for (const [ox, oy] of [[0, 0], [W - 16, 0], [0, H - 16], [W - 16, H - 16]]) {
    for (let y = oy; y < oy + 16; y++) {
      let p = frameBase + (y * W + ox) * 4;
      for (let x = 0; x < 16; x++, p += 4) { sumR += buf[p]; sumG += buf[p + 1]; sumB += buf[p + 2]; n++; }
    }
  }
  const R = sumR / n, G = sumG / n, B = sumB / n;
  return { G, ex: G - Math.max(R, B) };
}

/**
 * 对一帧（512×512 RGBA）就地做解混/Despill/透明归零/1px 孤立噪点清除。
 * 线性混合模型：excess_obs = alpha*excess_fg + (1-alpha)*excess_bg，前景 palette 满足 excess_fg<=10，
 * 故对 excess>10 的像素：alpha = 1 - (excess-10)/(ex_bg-10)，ex_bg 取四角背景绿超量。
 * 说明：原规范分母用 (G_bg-18) 而纯绿背景 excess 本身≈G_bg-max(R,B)≈227，导致 alpha≈0.044 卡在 0.04 上方、
 * 整片背景残留 A≈11；这里改用 ex_bg-10 并把低透明度透明阈值调到 0.08，纯绿背景才能干净归零。
 */
function processFrame(buf, frameBase, alpha, stats) {
  const px = W * H;
  const bg = estimateBg(buf, frameBase);
  if (bg.G < stats.gbgMin) stats.gbgMin = bg.G;
  if (bg.G > stats.gbgMax) stats.gbgMax = bg.G;
  if (bg.ex < stats.exBgMin) stats.exBgMin = bg.ex;
  if (bg.ex > stats.exBgMax) stats.exBgMax = bg.ex;
  const denom = Math.max(40, bg.ex - 10);
  const ALPHA_CUTOFF = 0.08;

  // pass 1：颜色解混 + alpha 计算
  for (let i = 0; i < px; i++) {
    const p = frameBase + i * 4;
    const R = buf[p], G = buf[p + 1], B = buf[p + 2];
    const m = R > B ? R : B;
    const excess = G - m;
    if (excess <= 10) {
      // 完全前景：保持原色，不半透
      alpha[i] = 255;
    } else {
      let t = (excess - 10) / denom;
      if (t < 0) t = 0; else if (t > 1) t = 1;
      const a = 1 - t;
      if (a < ALPHA_CUTOFF) {
        // 完全透明背景：RGB 归零
        buf[p] = 0; buf[p + 1] = 0; buf[p + 2] = 0;
        alpha[i] = 0;
      } else {
        // 边缘抗锯齿过渡像素：彻底去绿并还原前景色
        const Gclean = m;
        const R2 = Math.round(R / a), G2 = Math.round(Gclean / a), B2 = Math.round(B / a);
        buf[p] = R2 > 255 ? 255 : R2;
        buf[p + 1] = G2 > 255 ? 255 : G2;
        buf[p + 2] = B2 > 255 ? 255 : B2;
        alpha[i] = Math.round(a * 255);
      }
    }
  }

  // pass 2：轻量 1px 孤立噪点清除（仅处理图像内部像素）
  for (let y = 1; y < H - 1; y++) {
    for (let x = 1; x < W - 1; x++) {
      const i = y * W + x;
      if (alpha[i] > 0 && alpha[i - 1] === 0 && alpha[i + 1] === 0 && alpha[i - W] === 0 && alpha[i + W] === 0) {
        alpha[i] = 0;
        const p = frameBase + i * 4;
        buf[p] = 0; buf[p + 1] = 0; buf[p + 2] = 0;
      }
    }
  }

  // 写回 alpha，并统计
  let opaque = 0, edge = 0, clear = 0, maxEdgeExcess = 0;
  for (let i = 0; i < px; i++) {
    const a = alpha[i];
    const p = frameBase + i * 4;
    buf[p + 3] = a;
    if (a === 0) clear++;
    else if (a === 255) opaque++;
    else {
      edge++;
      const m = Math.max(buf[p], buf[p + 2]);
      const ex = buf[p + 1] - m;
      if (ex > maxEdgeExcess) maxEdgeExcess = ex;
    }
  }
  stats.opaque += opaque; stats.edge += edge; stats.clear += clear;
  if (maxEdgeExcess > stats.maxEdgeExcess) stats.maxEdgeExcess = maxEdgeExcess;
}

function packMasks(webm, frames, maskPath) {
  const rawFile = path.join(TMP, '_mask.rgba');
  run(FFMPEG, ['-y', '-v', 'error', '-c:v', 'libvpx-vp9', '-i', webm,
    '-vf', `scale=${GRID}:${GRID_H}:flags=area`, '-f', 'rawvideo', '-pix_fmt', 'rgba', rawFile], 'mask decode ' + path.basename(webm));
  const raw = fs.readFileSync(rawFile);
  const npx = raw.length >> 2;
  const perFrame = GRID * GRID_H;
  const total = Math.floor(npx / perFrame);
  if (total !== frames) throw new Error(`mask frame mismatch for ${path.basename(webm)}: ${total} vs ${frames}`);
  const nbytes = (perFrame + 7) >> 3;
  const data = [];
  for (let f = 0; f < total; f++) {
    const base = f * perFrame * 4;
    const bytes = Buffer.alloc(nbytes);
    for (let i = 0; i < perFrame; i++) {
      const a = raw[base + i * 4 + 3];
      if (a > 40) bytes[i >> 3] |= (1 << (i & 7));
    }
    data.push(bytes.toString('base64'));
  }
  fs.writeFileSync(maskPath, JSON.stringify({ grid: [GRID, GRID_H], frames: total, data }), 'utf8');
  fs.rmSync(rawFile, { force: true });
  return total;
}

function main() {
  if (!fs.existsSync(FFMPEG)) throw new Error('ffmpeg not found: ' + FFMPEG);
  if (!fs.existsSync(FFPROBE)) throw new Error('ffprobe not found: ' + FFPROBE);
  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.mkdirSync(THUMB_DIR, { recursive: true });
  fs.mkdirSync(TMP, { recursive: true });

  const manifest = { version: 1, canvas: [W, H], baselineY: BASELINE_Y, clips: {} };
  const report = [];

  for (const clip of CLIPS) {
    if (!fs.existsSync(clip.src)) throw new Error('missing source: ' + clip.src);
    const outWebm = path.join(OUT_DIR, clip.name + '.webm');
    const rawSrc = path.join(TMP, clip.name + '_src.rgba');
    const rawProc = path.join(TMP, clip.name + '_proc.rgba');

    // 1) 绿幕 MP4 → 512×512@24fps RGBA raw
    run(FFMPEG, ['-y', '-v', 'error', '-i', clip.src,
      '-vf', `crop=720:720:280:0,fps=${FPS},scale=${W}:${H}:flags=lanczos`,
      '-f', 'rawvideo', '-pix_fmt', 'rgba', rawSrc], 'decode ' + clip.name);

    const buf = fs.readFileSync(rawSrc);
    const frameBytes = W * H * 4;
    if (buf.length % frameBytes !== 0) throw new Error(`${clip.name}: raw length ${buf.length} not aligned to ${frameBytes}`);
    const frames = buf.length / frameBytes;
    if (!frames) throw new Error(`${clip.name}: 0 frames`);

    const stats = { gbgMin: 255, gbgMax: 0, exBgMin: 255, exBgMax: 0, opaque: 0, edge: 0, clear: 0, maxEdgeExcess: -999 };
    const alpha = new Uint8Array(W * H);
    for (let f = 0; f < frames; f++) processFrame(buf, f * frameBytes, alpha, stats);
    fs.writeFileSync(rawProc, buf);
    fs.rmSync(rawSrc, { force: true });

    // 2) 处理后 RGBA → 透明 VP9 WebM
    run(FFMPEG, ['-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba',
      '-s', `${W}x${H}`, '-r', String(FPS), '-i', rawProc,
      '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '24',
      '-auto-alt-ref', '0', '-an', outWebm], 'encode ' + clip.name);
    fs.rmSync(rawProc, { force: true });

    // 3) 遮罩（同 build_clips.py：libvpx 解码 → 64×64 area → alpha>40 bitset base64）
    const maskName = `mask_${clip.name}.json`;
    const maskPath = path.join(OUT_DIR, maskName);
    const maskFrames = packMasks(outWebm, frames, maskPath);

    // 4) 96×96 透明缩略图（t=1.5s）
    const thumbPath = path.join(THUMB_DIR, `CHIBI_${clip.name.toUpperCase()}.webp`);
    run(FFMPEG, ['-y', '-v', 'error', '-c:v', 'libvpx-vp9', '-ss', '1.5', '-i', outWebm,
      '-frames:v', '1',
      '-vf', 'scale=96:96:force_original_aspect_ratio=decrease,pad=96:96:(ow-iw)/2:(oh-ih)/2:color=0x00000000',
      '-c:v', 'libwebp', '-lossless', '0', '-q:v', '80', thumbPath], 'thumb ' + clip.name);

    // 5) t=1.5s 原始 RGBA 帧（供质检拼图，直接存 PNG 带 alpha）
    const qaFrame = path.join(TMP, `frame_${clip.name}.png`);
    run(FFMPEG, ['-y', '-v', 'error', '-c:v', 'libvpx-vp9', '-ss', '1.5', '-i', outWebm,
      '-frames:v', '1', qaFrame], 'qa frame ' + clip.name);

    const probed = probe(outWebm);
    if (probed.width !== String(W) || probed.height !== String(H)) throw new Error(`${clip.name}: unexpected size ${probed.width}x${probed.height}`);
    if (probed.alpha_mode !== '1') throw new Error(`${clip.name}: alpha_mode=${probed.alpha_mode} (expected 1)`);

    const duration = Number((frames / FPS).toFixed(6));
    manifest.clips[clip.id] = {
      file: clip.name + '.webm',
      group: clip.group,
      fps: FPS,
      frames,
      duration,
      loop: true,
      mask: { file: `chibi/${maskName}`, grid: [GRID, GRID_H], frames: maskFrames },
    };

    const total = frames * W * H;
    report.push({
      id: clip.id, frameCount: frames, duration, maskFrames,
      gbg: `${stats.gbgMin.toFixed(1)}..${stats.gbgMax.toFixed(1)}`,
      exBg: `${stats.exBgMin.toFixed(1)}..${stats.exBgMax.toFixed(1)}`,
      opaquePct: +(stats.opaque / total * 100).toFixed(2),
      edgePct: +(stats.edge / total * 100).toFixed(2),
      clearPct: +(stats.clear / total * 100).toFixed(2),
      maxEdgeExcess: stats.maxEdgeExcess,
      webmBytes: fs.statSync(outWebm).size,
      thumbBytes: fs.statSync(thumbPath).size,
      probe: `${probed.codec_name} ${probed.width}x${probed.height} ${probed.r_frame_rate} alpha=${probed.alpha_mode}`,
    });
  }

  // 写 chibi.json
  fs.writeFileSync(path.join(ASSETS, 'chibi.json'), JSON.stringify(manifest, null, 2) + '\n', 'utf8');

  // 深炭黑 #151217 底 3×2 质检拼图（1536×1024）
  const qaOut = path.join(TMP, 'qa_chibi_dark.png');
  const names = CLIPS.map(c => `frame_${c.name}.png`);
  const qaArgs = ['-y', '-v', 'error',
    '-f', 'lavfi', '-i', 'color=c=0x151217:s=1536x1024',
    ...names.flatMap(n => ['-i', path.join(TMP, n)]),
    '-filter_complex',
    '[0:v][1:v]overlay=0:0[a];[a][2:v]overlay=512:0[b];[b][3:v]overlay=1024:0[c];' +
    '[c][4:v]overlay=0:512[d];[d][5:v]overlay=512:512[e];[e][6:v]overlay=1024:512,format=rgb24[out]',
    '-map', '[out]', '-frames:v', '1', '-update', '1', qaOut];
  run(FFMPEG, qaArgs, 'qa collage');

  console.log('\n=== build_chibi summary ===');
  for (const r of report) console.log(JSON.stringify(r));
  console.log('chibi.json  ->', path.join(ASSETS, 'chibi.json'));
  console.log('qa collage  ->', qaOut, fs.existsSync(qaOut) ? fs.statSync(qaOut).size + 'B' : 'MISSING');
}

main();
