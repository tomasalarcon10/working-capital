$ErrorActionPreference = "Continue"
$d = Join-Path $PSScriptRoot "balances"
New-Item -ItemType Directory -Force -Path $d | Out-Null
$ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131 Safari/537.36"
$p2 = [int][double]::Parse((Get-Date -UFormat %s))
$tickers = @("NVDA","INTC","TSM","005930.KS","000660.KS","ASML","MSFT","ORCL","IBM","PLTR","SAP","TCS.NS","V","MA","GOOGL","META","AMZN","NFLX","SPOT","0700.HK","BABA","PDD","MELI","AAPL","SONY","TSLA","TM","RACE","ITX.MC","MC.PA","DIS","PFE","AZN","NVS","NVO","KO","OR.PA","XOM","CVX","PBR","EC","SHEL","TTE","BP","2222.SR","0857.HK","RELIANCE.NS","BHP","VALE","2010.SR","GE","SIE.DE","AIR.PA","AMX","7010.SR","EAND.AE","2082.SR","EMAAR.AE","IHC.AE","AXP","NU","GS","MS","BRK-A","ALV.DE","9984.T","JPM","C","WFC","BAC","CIB","AVAL","HSBC","SAN","BBVA","1180.SR","EMIRATESNBD.AE","FAB.AE","QNBK.QA","1120.SR","MUFG","1398.HK","D05.SI","CBA.AX","HDB")
foreach ($t in $tickers) {
  $u = "https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/" + [uri]::EscapeDataString($t) + "?type=annualAccountsReceivable,annualInventory,annualAccountsPayable,annualTotalRevenue,annualCostOfRevenue,annualCashAndCashEquivalents,annualCurrentAssets,annualCurrentLiabilities,annualOperatingCashFlow&period1=1420070400&period2=$p2"
  try { Invoke-WebRequest -Uri $u -UserAgent $ua -OutFile (Join-Path $d ($t + ".json")) -UseBasicParsing; Write-Host "ok $t" } catch { Write-Host "falla $t" }
  Start-Sleep -Milliseconds 400
}
Write-Host "Listo:" (Get-ChildItem $d).Count "archivos"
