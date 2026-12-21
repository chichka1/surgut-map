$ErrorActionPreference = 'Stop'
$localDir = Join-Path $PSScriptRoot '../.local'
New-Item -ItemType Directory -Force $localDir | Out-Null
Push-Location $localDir
try {
    if (Test-Path cluster/PG_VERSION) { throw 'Existing cluster. Use scripts/db.py check.' }
    function Get-VerifiedArchive($url, $name, $hash) {
        if (!(Test-Path $name)) {
            curl.exe -fsSL --retry 2 -o $name $url
            if ($LASTEXITCODE) { throw "Download failed: $url" }
        }
        if ((Get-FileHash $name).Hash -ne $hash) { throw "Unexpected SHA256 for $name" }
    }
    Get-VerifiedArchive 'https://get.enterprisedb.com/postgresql/postgresql-17.8-1-windows-x64-binaries.zip' pg.zip '46E7E920318FEC3B37BB8490F249C5639BF18F4963B2938010588B81CC5EF03A'
    $bundle = 'postgis-bundle-pg17-3.7.0x64'
    Get-VerifiedArchive "https://download.osgeo.org/postgis/windows/pg17/$bundle.zip" gis.zip '719F633CB69FC847EDB8CAED5BF2E90E6C2C5F41DAD198272AB9E1F4AADAEB76'
    tar.exe -xf pg.zip pgsql/bin pgsql/lib pgsql/share
    if ($LASTEXITCODE) { throw 'PostgreSQL extraction failed' }
    tar.exe -xf gis.zip --strip-components 1 -C pgsql "$bundle/bin" "$bundle/lib" "$bundle/share"
    if ($LASTEXITCODE) { throw 'PostGIS extraction failed' }
    Copy-Item pgsql/bin/postgisgui/libbrotli*.dll pgsql/bin -Force
    $gitRoot = Split-Path (Split-Path (Get-Command git.exe).Source)
    $dll = @('ucrt64','mingw64') | ForEach-Object { Join-Path $gitRoot "$_/bin/libnghttp2-14.dll" } | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (!$dll) { throw 'libnghttp2-14.dll missing in Git for Windows' }
    Copy-Item -LiteralPath $dll -Destination pgsql/bin -Force
} finally {
    Pop-Location
}
