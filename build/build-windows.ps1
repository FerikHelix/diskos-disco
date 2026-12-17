# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
# build-windows.ps1 - native Windows x64 onedir build for diskOS Disco!.
# Run from the installer root with native Windows x64 CPython 3.11-3.14.
# Populate vendor/windows-x86_64 first with MSYS2 bash build/build-windows-tools.sh.
# Optional -Wheelhouse <dir> makes the hash-locked pip install fully offline.
param(
    [ValidateNotNullOrEmpty()][string]$Wheelhouse
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$wheelhousePath = $null
if ($PSBoundParameters.ContainsKey('Wheelhouse')) {
    $wheelhousePath = (Resolve-Path -LiteralPath $Wheelhouse).ProviderPath
    if (-not (Test-Path -LiteralPath $wheelhousePath -PathType Container)) {
        throw 'Wheelhouse must be an existing directory'
    }
}
Push-Location $root
$savedPythonEnv = @{}
try {
    foreach ($name in @('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP')) {
        $savedPythonEnv[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
        [Environment]::SetEnvironmentVariable($name, $null, 'Process')
    }
    python -I -c "import platform, sys; sys.exit(0 if platform.system() == 'Windows' and platform.machine().lower() in ('amd64', 'x86_64') and sys.maxsize > 2**32 else 'Requires native Windows x64 Python')"
    if ($LASTEXITCODE -ne 0) { throw 'Unsupported build Python' }
    $vendor = Join-Path $root 'vendor/windows-x86_64'
    $required = @('usbboot.exe', 'mksquashfs.exe', 'unsquashfs.exe', 'bind_winusb.exe',
                  'msys-2.0.dll', 'MANIFEST.txt', 'my_write6_dram.bin', 'disc_spl_lpddr3.bin')
    $missing = @($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $vendor $_) -PathType Leaf) })
    if ($missing.Count -gt 0) {
        throw ("Missing vendor/windows-x86_64 files: " + ($missing -join ', ') +
               ". Run build/build-windows-tools.sh in MSYS2 first.")
    }
    python -I -c "import sys; sys.path.insert(0, r'$root'); from diskos_installer import bundle; bundle.verify_windows_flash_bundle(); bundle.verify_windows_driver_bundle()"
    if ($LASTEXITCODE -ne 0) { throw 'Windows native tool manifest verification failed' }

    $run = Join-Path $root ('build/dist/windows/' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $run -Force | Out-Null
    $venv = Join-Path $run 'venv'
    python -I -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create build venv' }
    $buildPython = Join-Path $venv 'Scripts/python.exe'
    $installArgs = @('--require-hashes', '--only-binary=:all:', '-r', 'build/windows-build.lock')
    if ($wheelhousePath) {
        $installArgs += @('--no-index', '--find-links', $wheelhousePath)
    }
    $savedPipEnv = @{}
    try {
        foreach ($entry in [Environment]::GetEnvironmentVariables('Process').GetEnumerator()) {
            if ($entry.Key -like 'PIP_*') {
                $savedPipEnv[$entry.Key] = $entry.Value
                [Environment]::SetEnvironmentVariable($entry.Key, $null, 'Process')
            }
        }
        [Environment]::SetEnvironmentVariable('PIP_CONFIG_FILE', 'NUL', 'Process')
        & $buildPython -I -m pip --isolated --disable-pip-version-check install --no-cache-dir @installArgs
        if ($LASTEXITCODE -ne 0) { throw 'Could not install build requirements' }
    } finally {
        [Environment]::SetEnvironmentVariable('PIP_CONFIG_FILE', $null, 'Process')
        foreach ($name in $savedPipEnv.Keys) {
            [Environment]::SetEnvironmentVariable($name, $savedPipEnv[$name], 'Process')
        }
    }
    $dist = Join-Path $run 'dist'
    $work = Join-Path $run 'work'
    & $buildPython -I -m PyInstaller --clean --noconfirm --distpath $dist --workpath $work build/diskos-installer.spec
    if ($LASTEXITCODE -ne 0) { throw 'Onedir build failed' }
    $stage = Join-Path $run 'diskos-installer-windows-x86_64'
    Copy-Item -LiteralPath (Join-Path $dist 'diskos-installer') -Destination $stage -Recurse
    foreach ($item in @(
        @('LICENSE', 'LICENSE'), @('NOTICE.md', 'NOTICE.md'), @('README.md', 'README.md'),
        @('build/windows-build.lock', 'windows-build.lock'),
        @('build/WINDOWS_FROZEN_DEPENDENCIES.md', 'WINDOWS_FROZEN_DEPENDENCIES.md'),
        @('build/WINDOWS_RECOVERY.txt', 'RECOVERY.txt'),
        @('docs/WINDOWS.md', 'README-WINDOWS.md')
    )) {
        $source = Join-Path $root $item[0]
        if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
            throw "Missing Windows sidecar: $($item[0])"
        }
        Copy-Item -LiteralPath $source -Destination (Join-Path $stage $item[1])
    }
    Copy-Item -LiteralPath (Join-Path $root 'licenses') -Destination (Join-Path $stage 'licenses') -Recurse
    Copy-Item -LiteralPath (Join-Path $root 'corresponding-source/README.md') -Destination (Join-Path $stage 'CORRESPONDING_SOURCE.md')
    $inventory = & $buildPython -I -c @'
import hashlib, os, sys
root = os.path.abspath(sys.argv[1])
records = []
for folder, dirs, files in os.walk(root, followlinks=False):
    dirs.sort()
    for name in sorted(files):
        path = os.path.join(folder, name)
        if os.path.islink(path):
            raise SystemExit('refusing symlink in package: ' + path)
        rel = os.path.relpath(path, root).replace(os.sep, '/')
        if rel == 'SHA256SUMS':
            continue
        with open(path, 'rb') as stream:
            digest = hashlib.sha256(stream.read()).hexdigest()
        records.append((rel, digest))
with open(os.path.join(root, 'SHA256SUMS'), 'w', encoding='utf-8', newline='\n') as out:
    for rel, digest in sorted(records):
        out.write(digest + '  ' + rel + '\n')
'@ $stage
    if ($LASTEXITCODE -ne 0) { throw 'Could not write package SHA256SUMS' }
    $zip = Join-Path $run 'diskOS-Disco-for-Windows.zip'
    & $buildPython -I -c @'
import os, sys, zipfile
root, out = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(folder, name)
            if os.path.islink(path):
                raise SystemExit('refusing symlink in package: ' + path)
            rel = os.path.join(os.path.basename(root), os.path.relpath(path, root)).replace(os.sep, '/')
            info = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(path, 'rb') as stream:
                archive.writestr(info, stream.read())
'@ $stage $zip
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Windows ZIP' }
    $zipHash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    Set-Content -LiteralPath ($zip + '.sha256') -Value ($zipHash + '  ' + (Split-Path $zip -Leaf)) -Encoding Ascii
    Write-Host "ZIP: $zip"
    Write-Host "SHA256: $zipHash"
} finally {
    foreach ($name in $savedPythonEnv.Keys) {
        [Environment]::SetEnvironmentVariable($name, $savedPythonEnv[$name], 'Process')
    }
    Pop-Location
}
