# ============================================================================
# scripts/monitoring_demo.ps1 - cross-platform twin of monitoring_demo.sh
#
# Collects system monitoring / administration evidence on the local test
# host (Windows).  On the Ubuntu server run scripts/monitoring_demo.sh
# instead - it captures the Linux equivalents (top, free, df, ss, ufw,
# journalctl, systemctl).
#
#   powershell -ExecutionPolicy Bypass -File monitoring_demo.ps1 [output-file]
# ============================================================================
param([string]$Out = "$PSScriptRoot\..\docs\evidence\monitoring_output.txt")

$lines = @()
function Add-Section($title) {
    $script:lines += ""
    $script:lines += "--- $title " + ("-" * [Math]::Max(0, 60 - $title.Length))
}

$lines += "============================================================"
$lines += " Server monitoring & administration evidence"
$lines += " Generated: $((Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss')) UTC on $env:COMPUTERNAME"
$lines += " Environment: local test host (Windows). Linux equivalent: scripts/monitoring_demo.sh"
$lines += "============================================================"

Add-Section "[1] OS and kernel"
$osInfo = Get-CimInstance Win32_OperatingSystem
$lines += "$($osInfo.Caption) - build $($osInfo.BuildNumber) - $($osInfo.OSArchitecture)"
$lines += "Kernel: $([System.Environment]::OSVersion.VersionString)"

Add-Section "[2] CPU"
$cpu = Get-CimInstance Win32_Processor
$lines += "$($cpu.Name) - $($cpu.NumberOfCores) core(s) - $($cpu.MaxClockSpeed) MHz max"

Add-Section "[3] Memory"
$lines += "Total: $([math]::Round($osInfo.TotalVisibleMemorySize/1MB,2)) GiB - Free: $([math]::Round($osInfo.FreePhysicalMemory/1MB,2)) GiB - Used: $([math]::Round(($osInfo.TotalVisibleMemorySize - $osInfo.FreePhysicalMemory)/1MB,2)) GiB"

Add-Section "[4] Disk usage"
$lines += (Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | ForEach-Object {
    $usedPct = [math]::Round(($_.Size - $_.FreeSpace) / $_.Size * 100, 1)
    "  $($_.DeviceID) $([math]::Round($_.Size/1GB,1)) GB total - $([math]::Round($_.FreeSpace/1GB,1)) GB free - $usedPct percent used" })

Add-Section "[5] Top processes by memory"
$lines += (Get-Process | Sort-Object WS -Descending | Select-Object -First 8 |
    ForEach-Object { "  {0,-28} PID {1,-7} {2,8:N0} MB" -f $_.ProcessName, $_.Id, ($_.WS/1MB) })

Add-Section "[6] Listening ports (ss -tulpn equivalent)"
$lines += (Get-NetTCPConnection -State Listen | Sort-Object LocalPort -Unique |
    Select-Object -First 15 | ForEach-Object {
        $p = (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName
        "  {0,-24} {1,-7} {2}" -f "$($_.LocalAddress):$($_.LocalPort)", $_.OwningProcess, $p })

Add-Section "[7] Firewall status"
$lines += (Get-NetFirewallProfile | ForEach-Object {
    "  $($_.Name): enabled=$($_.Enabled) default_in=$($_.DefaultInboundAction) default_out=$($_.DefaultOutboundAction)" })

Add-Section "[8] Application and database service status"
$app = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
$db  = Get-NetTCPConnection -LocalPort 5433 -State Listen -ErrorAction SilentlyContinue
$lines += "  agentic-ai (uvicorn :8000): $(if ($app) { 'LISTENING (pid ' + $app[0].OwningProcess + ')' } else { 'not running' })"
$lines += "  postgresql  (:5433)       : $(if ($db) { 'LISTENING (pid ' + $db[0].OwningProcess + ')' } else { 'not running' })"

Add-Section "[9] Recent application activity (log tail)"
$log = "$PSScriptRoot\..\docs\evidence\uvicorn.log"
if (Test-Path $log) { $lines += (Get-Content $log -Tail 8) } else { $lines += "  (uvicorn log not captured)" }

Add-Section "[10] Uptime"
$up = (Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$lines += "  host uptime: $([math]::Floor($up.Days))d $($up.Hours)h $($up.Minutes)m"

$lines | Out-File -Encoding utf8 $Out
Write-Output "Saved monitoring evidence to: $Out"
