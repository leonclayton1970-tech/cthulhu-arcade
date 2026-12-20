# Write a console backup image (.img.gz) to the 32 GB SD card in the NORELSYS USB reader, then read the card
# back and check it matches. Runs elevated (raw disk writes need administrator rights).
# Guards: disk 2 must be the NORELSYS 1081CS0 USB device of exactly 31,914,983,424 bytes (the console card's
# size; the old Pandora card is 31,266,439,168, so it can never match), and not a boot or system disk.
# The image hash is checked as it is written, and the card is read back and hashed afterwards.
# Raw access: CreateFile on \\.\PhysicalDriveN (https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew,
# "Physical Disks and Volumes" section). .NET Framework's FileStream refuses \\.\ paths, hence the P/Invoke.
# Windows blocks raw writes inside a mounted volume, so the card's partition table is cleared first (Clear-Disk).
param([string]$Image, [long]$Length, [string]$Sha256, [int]$DiskNumber = 2)
$ErrorActionPreference = 'Stop'
$log = (Join-Path $env:TEMP "cthulhu-write.log")
Set-Content -Path $log -Value ''
function Log($m) { $line = "$(Get-Date -Format 'HH:mm:ss') $m"; Add-Content -Path $log -Value $line; Write-Host $line }

Add-Type -TypeDefinition @"
using System; using System.IO; using System.Runtime.InteropServices; using Microsoft.Win32.SafeHandles;
public static class RawDisk {
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern SafeFileHandle CreateFile(string name, uint access, uint share, IntPtr sec, uint disposition, uint flags, IntPtr template);
    public static FileStream Open(string path, bool write) {
        uint access = write ? 0xC0000000u : 0x80000000u;          // GENERIC_READ | GENERIC_WRITE, or GENERIC_READ
        uint flags = write ? 0x80000000u : 0u;                    // FILE_FLAG_WRITE_THROUGH when writing
        SafeFileHandle h = CreateFile(path, access, 3u, IntPtr.Zero, 3u, flags, IntPtr.Zero);  // share read|write, OPEN_EXISTING
        if (h.IsInvalid) throw new IOException("CreateFile " + path + " failed, Win32 error " + Marshal.GetLastWin32Error());
        return new FileStream(h, write ? FileAccess.ReadWrite : FileAccess.Read, 1);
    }
}
"@

function Hex($bytes) { -join ($bytes | ForEach-Object { $_.ToString('x2') }) }

try {
    $d = Get-Disk -Number $DiskNumber
    if ($d.Size -ne 31914983424 -or $d.FriendlyName -notlike 'NORELSYS 1081CS0*' -or $d.BusType -ne 'USB' -or $d.IsBoot -or $d.IsSystem) {
        throw "Disk $DiskNumber is not the expected 32 GB card in the NORELSYS reader ($($d.FriendlyName), $($d.Size) bytes). Nothing written."
    }
    if (-not (Test-Path -LiteralPath $Image)) { throw "Image not found: $Image" }
    Log "Card checked: $($d.FriendlyName), $($d.Size) bytes. Clearing its partition table."
    if ($d.PartitionStyle -ne 'RAW') { Clear-Disk -Number $DiskNumber -RemoveData -RemoveOEM -Confirm:$false }

    $dev = "\\.\PhysicalDrive$DiskNumber"
    $buf = New-Object byte[] (4MB)
    $in = [IO.File]::OpenRead($Image)
    $gz = New-Object IO.Compression.GZipStream($in, [IO.Compression.CompressionMode]::Decompress)
    $out = [RawDisk]::Open($dev, $true)
    $sha = [Security.Cryptography.SHA256]::Create()
    $done = 0L; $t0 = Get-Date; $next = 1GB
    Log ("Writing {0:N1} GB." -f ($Length / 1GB))
    while ($true) {
        $n = 0
        while ($n -lt $buf.Length) { $r = $gz.Read($buf, $n, $buf.Length - $n); if ($r -le 0) { break }; $n += $r }
        if ($n -eq 0) { break }
        if ($n % 512 -ne 0) { throw "Image is not a whole number of 512-byte sectors." }
        $out.Write($buf, 0, $n)
        [void]$sha.TransformBlock($buf, 0, $n, $null, 0)
        $done += $n
        if ($done -ge $next) {
            $s = ((Get-Date) - $t0).TotalSeconds
            Log ("written {0:N1} of {1:N1} GB, {2:N0} MB/s" -f ($done / 1GB), ($Length / 1GB), ($done / 1MB / $s))
            $next += 1GB
        }
        if ($n -lt $buf.Length) { break }
    }
    $out.Flush($true); $out.Close(); $gz.Close(); $in.Close()
    [void]$sha.TransformFinalBlock($buf, 0, 0)
    $written = Hex $sha.Hash
    if ($done -ne $Length) { throw "Wrote $done bytes, expected $Length." }
    if ($written -ne $Sha256) { throw "Image file hash $written does not match the expected $Sha256." }
    Log ("Write finished in {0:N0} min. Reading the card back to check it." -f (((Get-Date) - $t0).TotalMinutes))

    $rd = [RawDisk]::Open($dev, $false)
    $sha2 = [Security.Cryptography.SHA256]::Create()
    $left = $Length; $got = 0L; $t1 = Get-Date; $next = 1GB
    while ($left -gt 0) {
        $want = [int][Math]::Min([long]$buf.Length, $left)
        $n = 0
        while ($n -lt $want) { $r = $rd.Read($buf, $n, $want - $n); if ($r -le 0) { throw "Card read ended early at $($got + $n) bytes." }; $n += $r }
        [void]$sha2.TransformBlock($buf, 0, $n, $null, 0)
        $left -= $n; $got += $n
        if ($got -ge $next) {
            $s = ((Get-Date) - $t1).TotalSeconds
            Log ("checked {0:N1} of {1:N1} GB, {2:N0} MB/s" -f ($got / 1GB), ($Length / 1GB), ($got / 1MB / $s))
            $next += 1GB
        }
    }
    $rd.Close()
    [void]$sha2.TransformFinalBlock($buf, 0, 0)
    $readback = Hex $sha2.Hash
    if ($readback -ne $Sha256) { throw "Card read-back hash $readback does not match the image $Sha256." }
    Log "VERIFIED: the card matches the image byte for byte ($Sha256)."
    Log "DONE. You can close this window and take the card out."
} catch {
    Log "FAILED: $($_.Exception.Message)"
}
Read-Host 'Press Enter to close this window'
