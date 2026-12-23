$ids = Get-Process electron -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id
$killed = 0
foreach ($id in $ids) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id" -ErrorAction SilentlyContinue
  if ($p -and $p.CommandLine -like "*FemmeSoule*") {
    try { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue; $killed++ } catch {}
  }
}
Start-Sleep -Milliseconds 300
$left = Get-Process electron -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id
$ours = 0
foreach ($id in $left) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id" -ErrorAction SilentlyContinue
  if ($p -and $p.CommandLine -like "*FemmeSoule*") { $ours++ }
}
Write-Output ("killed " + $killed + ", left " + $ours)
