param([string]$FsxDir)
$ErrorActionPreference = 'Stop'
$pythonDir = Join-Path $env:LOCALAPPDATA 'LiteStar\Python312-x86'
$python = Join-Path $pythonDir 'python.exe'
if (!(Test-Path $python)) {
    $installer = Join-Path $env:TEMP ("litestar-python-" + [guid]::NewGuid() + ".exe")
    try {
        Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.10/python-3.12.10.exe' -OutFile $installer
        $signature = Get-AuthenticodeSignature $installer
        if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
            throw 'No se pudo verificar la firma del instalador de Python.'
        }
        $argsPython = "/quiet InstallAllUsers=0 TargetDir=`"$pythonDir`" Include_tcltk=1 Include_launcher=0 Include_test=0 PrependPath=0"
        $result = Start-Process $installer -ArgumentList $argsPython -Wait -PassThru
        if ($result.ExitCode -ne 0) { throw "Instalador Python: $($result.ExitCode)" }
    } finally {
        if (Test-Path $installer) { Remove-Item $installer }
    }
}
& $python -c "import tkinter, sys; sys.exit(sys.maxsize != 2147483647)"
if ($LASTEXITCODE -ne 0) { throw 'Se requiere Python x86 con Tk.' }
$probe = Join-Path $PSScriptRoot 'fsx.py'
& $python $probe
if ($LASTEXITCODE -eq 0) { exit 0 }

$steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
$roots = @($FsxDir)
if ($steam) {
    $libraries = @($steam)
    $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
    if (Test-Path $vdf) {
        foreach ($line in Get-Content $vdf) {
            if ($line -match '"path"\s+"([^"]+)"') { $libraries += $Matches[1].Replace('\\','\') }
        }
    }
    foreach ($library in $libraries) { $roots += Join-Path $library 'steamapps\common\FSX' }
}
$relative = 'SDK\Core Utilities Kit\SimConnect SDK\LegacyInterfaces\FSX-XPACK\SimConnect.msi'
$msi = $null
foreach ($root in $roots) {
    if ($root -and (Test-Path (Join-Path $root $relative))) { $msi = Join-Path $root $relative; break }
}
if (!$msi) {
    $root = (Read-Host 'Indica la carpeta de FSX Steam donde esta fsx.exe').Trim('"')
    $msi = Join-Path $root $relative
}
if (!(Test-Path $msi)) { throw "No se encontro $msi. Verifica los archivos del juego en Steam." }
$result = Start-Process msiexec.exe -Verb RunAs -ArgumentList "/i `"$msi`" /passive /norestart" -Wait -PassThru
if ($result.ExitCode -notin 0,3010) { throw "Instalador SimConnect: $($result.ExitCode)" }
& $python $probe
exit $LASTEXITCODE
