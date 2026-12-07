[CmdletBinding(DefaultParameterSetName='Install')]
param(
    [Parameter(ParameterSetName='Install')]
    [ValidateSet('32', '48', '64', '96')]
    [int]$Size = 48,

    [Parameter(Mandatory=$true, ParameterSetName='Restore')]
    [switch]$Restore
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$themeDir = Join-Path $env:LOCALAPPDATA 'GamerCatCursors'
$backup = Join-Path $themeDir 'previous-cursors.clixml'
$keyPath = 'Control Panel\Cursors'
$roles = [ordered]@{
    Arrow = 'arrow'; Hand = 'link'; Wait = 'wait'; AppStarting = 'progress'
    Help = 'help'; No = 'blocked'; IBeam = 'text'; Crosshair = 'precision'
    NWPen = 'pen'; SizeAll = 'move'; SizeNS = 'resize-ns'; SizeWE = 'resize-ew'
    SizeNWSE = 'resize-nwse'; SizeNESW = 'resize-nesw'; UpArrow = 'alternate'
    Pin = 'location'; Person = 'person'
}

if (-not ('GamerCat.NativeMethods' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace GamerCat {
    public static class NativeMethods {
        [DllImport("user32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        public static extern bool SystemParametersInfoW(uint action, uint param, IntPtr value, uint flags);
    }
}
'@
}

function Update-Pointers {
    if (-not [GamerCat.NativeMethods]::SystemParametersInfoW(0x57, 0, [IntPtr]::Zero, 2)) {
        throw 'Windows could not reload the cursor scheme.'
    }
}

function Get-CursorSettings($key, $names) {
    $values = $key.GetValueNames()
    foreach ($name in $names) {
        if ($values -contains $name) {
            [pscustomobject]@{
                Name = $name
                Present = $true
                Value = $key.GetValue($name, $null, 'DoNotExpandEnvironmentNames')
                Kind = $key.GetValueKind($name).ToString()
            }
        } else {
            [pscustomobject]@{ Name = $name; Present = $false; Value = $null; Kind = $null }
        }
    }
}

function Set-CursorSettings($key, $settings) {
    foreach ($entry in $settings) {
        if ($entry.Present) {
            $key.SetValue($entry.Name, $entry.Value, $entry.Kind)
        } else {
            $key.DeleteValue($entry.Name, $false)
        }
    }
}

$settingNames = @('') + @($roles.Keys) + @('Scheme Source')
if ($Restore) {
    if (-not (Test-Path -LiteralPath $backup -PathType Leaf)) {
        throw 'No previous Gamer Cat installation was saved for this Windows account.'
    }
    $desired = Import-Clixml -LiteralPath $backup
    if (@($desired).Count -ne $settingNames.Count -or
        @($desired | Where-Object { $_.Name -notin $settingNames }).Count -ne 0) {
        throw 'The cursor settings backup is invalid.'
    }
} else {
    $inputDir = Join-Path $PSScriptRoot "$Size"
    $pointerDir = Join-Path $themeDir "1.0\$Size"
    foreach ($file in $roles.Values) {
        $path = Join-Path $inputDir "$file.ani"
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            throw "Missing cursor file: $path"
        }
    }
    New-Item -ItemType Directory -Force -Path $pointerDir | Out-Null
    $desired = @(
        [pscustomobject]@{ Name = ''; Present = $true; Value = "Gamer Cat ($Size px)"; Kind = 'String' }
        [pscustomobject]@{ Name = 'Scheme Source'; Present = $true; Value = 2; Kind = 'DWord' }
        foreach ($role in $roles.Keys) {
            $name = "$($roles[$role]).ani"
            $path = Join-Path $pointerDir $name
            Copy-Item -LiteralPath (Join-Path $inputDir $name) -Destination $path -Force
            [pscustomobject]@{ Name = $role; Present = $true; Value = $path; Kind = 'String' }
        }
    )
}

$key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($keyPath, $true)
if ($null -eq $key) { throw 'Windows could not open the current user cursor settings.' }
try {
    $previous = @(Get-CursorSettings $key $settingNames)
    if (-not $Restore -and -not (Test-Path -LiteralPath $backup -PathType Leaf)) {
        Export-Clixml -InputObject $previous -LiteralPath "$backup.tmp"
        Move-Item -LiteralPath "$backup.tmp" -Destination $backup
    }
    try {
        Set-CursorSettings $key $desired
        Update-Pointers
    } catch {
        Set-CursorSettings $key $previous
        Update-Pointers
        throw
    }
} finally {
    $key.Dispose()
}

if ($Restore) {
    Remove-Item -LiteralPath $backup
    Write-Host 'Restored your previous cursor settings.'
} else {
    Write-Host "Applied Gamer Cat ($Size px) to your current Windows account."
}
