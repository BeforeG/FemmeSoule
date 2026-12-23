Add-Type @'
using System;
using System.Text;
using System.Runtime.InteropServices;
using System.Collections.Generic;
public class WinEnum {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern int GetClassNameA(IntPtr h, byte[] buf, int n);
  public struct RECT { public int L, T, R, B; }
  public static List<string> Go(uint[] pids) {
    var o = new List<string>();
    EnumWindows((h, l) => {
      uint pid; GetWindowThreadProcessId(h, out pid);
      foreach (var want in pids) {
        if (pid == want) {
          RECT r; GetWindowRect(h, out r);
          var buf = new byte[256];
          int n = GetClassNameA(h, buf, 256);
          string cls = (n > 0) ? Encoding.ASCII.GetString(buf, 0, n) : "";
          o.Add("pid=" + pid + " hwnd=" + h + " vis=" + IsWindowVisible(h) + " rect=" + r.L + "," + r.T + "," + r.R + "," + r.B + " class=" + cls);
        }
      }
      return true;
    }, IntPtr.Zero);
    return o;
  }
}
'@
$pids = @(Get-Process | Where-Object { $_.ProcessName -like '*Femme*' } | ForEach-Object { [uint32]$_.Id })
Write-Output ("pids=" + ($pids -join ','))
if ($pids.Count -gt 0) { [WinEnum]::Go($pids) | ForEach-Object { Write-Output $_ } }
