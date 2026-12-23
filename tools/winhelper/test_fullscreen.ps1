param([int]$Seconds = 4)
Add-Type -AssemblyName PresentationFramework
$w = New-Object System.Windows.Window
$w.WindowStyle = 'None'
$w.ResizeMode = 'NoResize'
$w.WindowState = 'Maximized'
$w.Topmost = $true
$w.Background = 'Black'
$w.Title = 'fullscreen-test'
$timer = New-Object System.Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromSeconds($Seconds)
$timer.Add_Tick({ $timer.Stop(); $w.Close() })
$timer.Start()
$w.ShowDialog() | Out-Null
