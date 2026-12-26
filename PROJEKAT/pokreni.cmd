@echo off
rem Pokrece celu aplikaciju od nule, jednom komandom (Windows, iz cmd-a ili PowerShell-a: .\pokreni.cmd,
rem ili duplim klikom na fajl):
rem   MiniStack i StackDeck -> npm paketi (samo prvi put) -> deploy -> punjenje tabele -> stranica u S3 bucket.
rem Na kraju ispise adresu stranice koju treba otvoriti u Chrome-u ili Firefox-u.
setlocal
cd /d "%~dp0"

if not exist .env (
  echo Nema .env fajla. Napravi ga iz .env.example i upisi svoj OCM_API_KEY.
  goto greska
)

echo === 1/5 MiniStack i StackDeck ===
docker compose up -d --wait || goto greska

if not exist node_modules (
  echo === 2/5 npm paketi ===
  call bin\npm.cmd install || goto greska
)

echo === 3/5 Deploy: tabela, Lambde, API, S3 bucket ===
call bin\npm.cmd run deploy || goto greska

echo === 4/5 Punjenje tabele punjacima sa Open Charge Map-a ===
call bin\npm.cmd run invoke -- syncChargers || goto greska

echo === 5/5 Stranica iz web\ u S3 bucket ===
call bin\npm.cmd run upload || goto greska

set KOD=0
goto kraj

:greska
echo.
echo GRESKA: pokretanje nije uspelo, pogledaj poruku iznad.
set KOD=1

:kraj
rem Kad se pokrene duplim klikom, prozor bi se odmah zatvorio, pa cekamo taster da se vidi link ili greska.
echo.
pause
exit /b %KOD%
