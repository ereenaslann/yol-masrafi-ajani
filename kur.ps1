# Yol Masrafı Ajanı kurulumu: ayar dosyası, masaüstü simgesi ve iki zamanlanmış görev.
# Tekrar çalıştırmak güvenlidir: kayıtlara ve var olan ayarlar.json'a dokunmaz.
# Yönetici izni gerekmez. kur.bat bu dosyayı çalıştırır.
$ErrorActionPreference = 'Stop'
$klasor = $PSScriptRoot

# 1. Python
$python = $null
foreach ($aday in 'py', 'python') {
    try {
        $yol = & $aday -c "import sys, tkinter; print(sys.executable if sys.version_info >= (3, 11) else '')"
        if ($LASTEXITCODE -eq 0 -and $yol) { $python = $yol; break }
    } catch { }
}
if (-not $python) { throw 'Python 3.11 veya üstü bulunamadı. python.org adresinden kurup tekrar dene.' }
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { throw "pythonw.exe bulunamadı: $pythonw" }

# 2. Ayar dosyası
$ayar = Join-Path $klasor 'ayarlar.json'
if (-not (Test-Path $ayar)) {
    Copy-Item (Join-Path $klasor 'ayarlar.ornek.json') $ayar
    Write-Host 'ayarlar.json oluşturuldu: içindeki proje adını, açıklamayı ve günlük ücreti kendine göre düzelt.'
}
$saat = [int]([IO.File]::ReadAllText($ayar) | ConvertFrom-Json).soru_saati_en_erken

# 3. Masaüstü simgesi (kısayol nesnesi Türkçe karakterli adı kaydedemeyebiliyor: sonradan adlandır)
$masaustu = [Environment]::GetFolderPath('Desktop')
$gecici = Join-Path $masaustu 'YolMasrafim-gecici.lnk'
$k = (New-Object -ComObject WScript.Shell).CreateShortcut($gecici)
$k.TargetPath = $pythonw
$k.Arguments = '"' + (Join-Path $klasor 'pencere.pyw') + '"'
$k.WorkingDirectory = $klasor
$k.IconLocation = "$env:SystemRoot\System32\imageres.dll,144"
$k.Save()
Move-Item $gecici (Join-Path $masaustu 'Yol Masrafım.lnk') -Force

# 4. Zamanlanmış görevler
function Add-AjanGorevi($ad, $tetik, $komut) {
    $x = { param($s) [Security.SecurityElement]::Escape($s) }
    $kullanici = & $x ([Security.Principal.WindowsIdentity]::GetCurrent().Name)
    $arg = & $x ('"' + (Join-Path $klasor 'ajan.py') + '" ' + $komut)
    $xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
<Triggers><CalendarTrigger>$tetik</CalendarTrigger></Triggers>
<Principals><Principal id="Author"><UserId>$kullanici</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
<Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT20H</ExecutionTimeLimit></Settings>
<Actions Context="Author"><Exec><Command>$(& $x $pythonw)</Command><Arguments>$arg</Arguments><WorkingDirectory>$(& $x $klasor)</WorkingDirectory></Exec></Actions>
</Task>
"@
    Register-ScheduledTask -TaskName $ad -Xml $xml -Force | Out-Null
}
$gun = (Get-Date).ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture)
$haftaici = '<Monday/><Tuesday/><Wednesday/><Thursday/><Friday/>'
$gunler = (1..7 | ForEach-Object { "<Day>$_</Day>" }) -join ''
$aylar = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
    'October', 'November', 'December' | ForEach-Object { "<$_/>" }) -join ''
Add-AjanGorevi 'YolMasrafi-GunlukSoru' ("<StartBoundary>${gun}T$('{0:00}' -f $saat):00:00</StartBoundary>" +
    "<ScheduleByWeek><DaysOfWeek>$haftaici</DaysOfWeek><WeeksInterval>1</WeeksInterval></ScheduleByWeek>") 'sor'
Add-AjanGorevi 'YolMasrafi-AylikOzet' ("<StartBoundary>${gun}T09:30:00</StartBoundary>" +
    "<ScheduleByMonth><DaysOfMonth>$gunler</DaysOfMonth><Months>$aylar</Months></ScheduleByMonth>") 'masraf --bildirim --otomatik'

Write-Host "Kurulum tamam. Masaüstündeki 'Yol Masrafım' simgesini açabilirsin."
