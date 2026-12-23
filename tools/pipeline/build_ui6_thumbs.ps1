# 从本地正版解包目录 export/FemmeSoule/ 切分 v0.3.0 UI6 贴图，并从 app/assets/video|chibi 抽取动作缩略图 (.webp)
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File tools\pipeline\build_ui6_thumbs.ps1
param(
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
)

$ErrorActionPreference = 'Stop'
$dstUi6 = Join-Path $RepoRoot 'app\assets\ui6'
$dstThumbs = Join-Path $RepoRoot 'app\assets\thumbs'
$art = Join-Path $RepoRoot 'export\FemmeSoule\art'

if (Test-Path $art) {
  Add-Type -AssemblyName System.Drawing
  New-Item -ItemType Directory -Force $dstUi6 | Out-Null
  function Cut($in, $out, $w, $h, $cx = 0, $cy = 0, $cw = 0, $ch = 0) {
    if (-not (Test-Path $in)) { Write-Warning "Missing source texture: $in"; return }
    $img = [System.Drawing.Image]::FromFile($in)
    if (-not $cw) { $cw = $img.Width }
    if (-not $ch) { $ch = $img.Height }
    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.PixelOffsetMode = 'HighQuality'
    $g.SmoothingMode = 'HighQuality'
    $attr = New-Object System.Drawing.Imaging.ImageAttributes
    $attr.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)
    $g.DrawImage($img, (New-Object System.Drawing.Rectangle 0, 0, $w, $h), $cx, $cy, $cw, $ch, [System.Drawing.GraphicsUnit]::Pixel, $attr)
    $bmp.Save((Join-Path $dstUi6 $out), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose(); $img.Dispose()
  }
  $gui = Join-Path $art 'ui_gui_atlas'
  $com = Join-Path $art 'ui_common'
  Cut "$gui\Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png" 'talk_box.png' 788 264
  Cut "$gui\Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png" 'smoke.png' 512 512 200 120 1570 440
  Cut "$gui\Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi.png" 'obi_fam.png' 436 36
  Cut "$gui\Bacchus_GUI_01_DaialogueBASE-01_DialogueBox_Obi.png" 'obi_dark.png' 436 36
  Cut "$gui\Bacchus_GUI_05_AcceptBUTTON_Base_Button_Normal.png" 'btn_normal.png' 470 82
  Cut "$gui\Bacchus_GUI_05_AcceptBUTTON_Base_Button_Hovered.png" 'btn_hover.png' 470 82
  Cut "$gui\Bacchus_GUI_05_AcceptBUTTON_Base_Button_Pressed.png" 'btn_pressed.png' 470 82
  Cut "$com\FRAME_HEADING_SERIF.png" 'frame_plate.png' 922 130 0 0 1844 260
  Cut "$com\line_0316.png" 'line.png' 906 4
  Cut "$com\fam_serif_Wait_icon.png" 'wait.png' 38 18
  Cut "$gui\Bacchus_GUI_28_MessageObi.png" 'msg_obi.png' 960 120 0 420 1920 240
  Cut "$gui\Bacchus_GUI_10_CoinFlip_coin_back.png" 'coin_back.png' 128 128
  Cut "$com\HELP_ICON.png" 'help.png' 64 64
  Write-Host "UI6 slices generated in $dstUi6"
} else {
  Write-Warning "Skipped UI6 slicing: $art not found."
}

$ff = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ($ff) {
  New-Item -ItemType Directory -Force $dstThumbs | Out-Null
  $videoDir = Join-Path $RepoRoot 'app\assets\video'
  if (Test-Path $videoDir) {
    Get-ChildItem -Path $videoDir -Filter '*.webm' | ForEach-Object {
      $out = Join-Path $dstThumbs ($_.BaseName + '.webp')
      & ffmpeg -y -hide_banner -loglevel error -c:v libvpx-vp9 -ss 0.35 -i $_.FullName -frames:v 1 -vf "scale=160:160:force_original_aspect_ratio=decrease,pad=160:160:(ow-iw)/2:(oh-ih)/2:color=0x00000000" -c:v libwebp -lossless 0 -q:v 80 $out
    }
  }
  $chibiDir = Join-Path $RepoRoot 'app\assets\chibi'
  if (Test-Path $chibiDir) {
    Get-ChildItem -Path $chibiDir -Filter '*.webm' | ForEach-Object {
      $name = 'CHIBI_' + $_.BaseName.ToUpper()
      $out = Join-Path $dstThumbs ($name + '.webp')
      & ffmpeg -y -hide_banner -loglevel error -c:v libvpx-vp9 -ss 0.35 -i $_.FullName -frames:v 1 -vf "scale=160:160:force_original_aspect_ratio=decrease,pad=160:160:(ow-iw)/2:(oh-ih)/2:color=0x00000000" -c:v libwebp -lossless 0 -q:v 80 $out
    }
  }
  Write-Host "Action thumbnails generated in $dstThumbs"
} else {
  Write-Warning "ffmpeg not found in PATH; skipped thumbnail extraction."
}
