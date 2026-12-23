param(
  [int]$ParentPid = 0,
  [int]$Interval = 600
)
Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class FgWin {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern IntPtr MonitorFromWindow(IntPtr h, uint flags);
  [DllImport("user32.dll")] public static extern bool GetMonitorInfo(IntPtr m, ref MONITORINFO mi);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  [StructLayout(LayoutKind.Sequential)] public struct MONITORINFO { public int cbSize; public RECT rcMonitor; public RECT rcWork; public uint dwFlags; }
}
"@ -ErrorAction SilentlyContinue

$skipClass = @('Progman','WorkerW','Shell_TrayWnd','Shell_SecondaryTrayWnd','Windows.UI.Core.CoreWindow','ApplicationFrameWindow')
while ($true) {
  $obj = [ordered]@{ fg = 0; title = ''; cls = ''; fullscreen = $false; rect = @(0,0,0,0); mon = @(0,0,0,0) }
  try {
    $h = [FgWin]::GetForegroundWindow()
    if ($h -ne [IntPtr]::Zero) {
      $pid2 = 0
      [void][FgWin]::GetWindowThreadProcessId($h, [ref]$pid2)
      $sb = New-Object System.Text.StringBuilder 512
      [void][FgWin]::GetWindowText($h, $sb, 512)
      $cb = New-Object System.Text.StringBuilder 256
      [void][FgWin]::GetClassName($h, $cb, 256)
      $obj.fg = [int]$pid2
      $obj.title = $sb.ToString()
      $obj.cls = $cb.ToString()
      $obj.rect = @(0,0,0,0)
      if ($pid2 -ne $ParentPid -and $pid2 -ne $PID -and ($skipClass -notcontains $cb.ToString())) {
        $r = New-Object 'FgWin+RECT'
        if ([FgWin]::GetWindowRect($h, [ref]$r)) {
          $mi = New-Object 'FgWin+MONITORINFO'
          $mi.cbSize = 40
          $mon = [FgWin]::MonitorFromWindow($h, 2)
          [void][FgWin]::GetMonitorInfo($mon, [ref]$mi)
          $rl = [int]$r.Left; $rt = [int]$r.Top
          $rw = [int]$r.Right - $rl; $rh = [int]$r.Bottom - $rt
          $ml = [int]$mi.rcMonitor.Left; $mt = [int]$mi.rcMonitor.Top
          $mw = [int]$mi.rcMonitor.Right - $ml; $mh = [int]$mi.rcMonitor.Bottom - $mt
          $obj.rect = @($rl, $rt, $rw, $rh)
          $obj.mon = @($ml, $mt, $mw, $mh)
          $cover = ($rl -le ($ml + 2)) -and ($rt -le ($mt + 2)) -and ($rw -ge ($mw - 4)) -and ($rh -ge ($mh - 4))
          $style = [FgWin]::GetWindowLong($h, -16)
          $hasCaption = (($style -band 0x00C00000) -ne 0)
          $isPopup = (($style -band 0x80000000) -ne 0)
          $obj.fullscreen = [bool]($cover -and ((-not $hasCaption) -or $isPopup))
        }
      }
    }
  } catch { [Console]::Error.WriteLine('ERR: ' + $_.Exception.Message) }
  $json = $obj | ConvertTo-Json -Compress
  [Console]::Out.WriteLine($json)
  [Console]::Out.Flush()
  Start-Sleep -Milliseconds $Interval
}
