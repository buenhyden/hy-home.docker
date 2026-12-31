# Server B network acceptance for POL-0111 (NET-W04-H01 and H02, D-WLAN-H02).
# Run on server B (Windows, PowerShell 7) as the account that runs the clients.
# It sends no real credential: refusal cases use the dummy pair probe:wrong.
# Output: a table on screen and hy-home-b-acceptance.csv in the current folder.
# TLS uses the default certificate validation; nothing disables it.
#Requires -Version 7.0
$ErrorActionPreference = 'Stop'
$Zone = 'hy.home.arpa'
$A = '192.168.0.13'
$Dummy = 'Basic ' + [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes('probe:wrong'))
$Sso = 'keycloak.hy.home.arpa'
$Uuid = '00000000-0000-0000-0000-000000000000'

function Case($Id, $HostName, $Path, $Expect, $Method = 'GET', $Location = '', $Headers = @{}) {
  [pscustomobject]@{ Id = $Id; Host = "$HostName.$Zone"; Path = $Path; Method = $Method
    Expect = $Expect; Location = $Location; Headers = $Headers }
}

$Cases = @(
  # SSO-only UIs: unauthenticated request is redirected to Keycloak.
  foreach ($h in 'qdrant','redisinsight','prometheus','loki','tempo','alloy','cadvisor','pyroscope','alertmanager','searxng','mailpit') {
    Case "$h/sso" $h '/' @(302) 'GET' $Sso
  }
  Case 'redisinsight/router/redisinsight-static' 'redisinsight' '/favicon.ico' @(302) 'GET' $Sso
  # Services with their own login or credential.
  Case 'traefik/router/dashboard' 'dashboard' '/' @(401)
  Case 'keycloak/router/keycloak' 'keycloak' '/' @(302) 'GET' $Sso
  Case 'oauth2-proxy/router/oauth2-proxy' 'auth' '/oauth2' @(302) 'GET' $Sso
  Case 'openbao/router/openbao' 'openbao' '/' @(307)
  Case 'seaweedfs-s3/router/s3' 's3' '/' @(403)
  Case 'grafana/router/grafana' 'grafana' '/' @(302)
  Case 'grafana/router/grafana-static' 'grafana' '/favicon.ico' @(200, 302)
  Case 'grafana/router/grafana-static-deny' 'grafana' '/favicon.ico' @(404, 405, 418) 'POST'
  Case 'gatus/router/gatus' 'status' '/' @(200)
  Case 'airflow-apiserver/router/airflow' 'airflow' '/' @(200)
  Case 'n8n/router/n8n' 'n8n' '/' @(200)
  # Storybook and its docs MCP were removed; their HOME routes are gone.
  Case 'storybook/retired' 'storybook' '/' @(404)
  Case 'storybook-mcp/retired' 'storybook-mcp' '/mcp' @(404)
  # The Hermes dashboard and its route are retired.
  Case 'hermes/dashboard-retired' 'hermes' '/' @(404)
  # Optional profiles that do not run on HOME today. The last three were stopped
  # for lack of use on 2026-12-26; running, they answer 302, and Dozzle 307.
  foreach ($h in 'pushgateway','flower','mlflow','kafbat-ui','dozzle') {
    Case "$h/inactive" $h '/' @(404)
  }
  # Retired from HOME (OpenSearch) or moved to a LAB (open-notebook, neo4j).
  foreach ($h in 'opensearch','opensearch-dashboard','open-notebook','neo4j') {
    Case "$h/inactive" $h '/' @(404)
  }
  # Machine APIs with a wrong credential.
  Case 'searxng-gate/router/searxng-api' 'searxng' '/search?q=probe&format=json' @(401) 'GET' '' @{ Authorization = $Dummy }
  Case 'prometheus/router/prometheus-api' 'prometheus' '/api/v1/query?query=up' @(401) 'GET' '' @{ Authorization = $Dummy }
  Case 'qdrant/router/qdrant-api' 'qdrant' '/collections/vault-notes' @(401) 'GET' '' @{ Authorization = $Dummy }
  Case 'crawl4ai-gate/router/crawl4ai-api' 'crawl4ai' '/crawl' @(401) 'POST' '' @{ Authorization = $Dummy }
  # Only POST /crawl is routed; the crawler's own monitor and token paths are not.
  Case 'crawl4ai/monitor-unrouted' 'crawl4ai' '/monitor' @(404)
  Case 'crawl4ai/token-unrouted' 'crawl4ai' '/token' @(404) 'POST'
  Case 'firecrawl-gate/router/firecrawl-api' 'firecrawl' '/v2/scrape' @(401) 'POST' '' @{ Authorization = $Dummy }
  # Only the v2 gate paths are routed; the API's v1 and admin paths are not.
  Case 'firecrawl/v1-unrouted' 'firecrawl' '/v1/scrape' @(404) 'POST'
  # B-only routes: B passes the source allowlist and stops at authentication.
  Case 'file/blog-export.yml/blog-export-read' 'blog-export' '/v1/exports' @(401)
  Case 'file/blog-export.yml/blog-export-ack' 'blog-export' "/v1/exports/$Uuid/acks" @(401) 'POST'
  Case 'file/blog-export.yml/blog-mail-triage-read' 'blog-export' '/v1/candidates?kind=mail&status=pending' @(401)
  Case 'file/blog-export.yml/blog-mail-triage' 'blog-export' "/v1/candidates/$Uuid/triage" @(401) 'POST'
  Case 'file/blog-export.yml/drive-export-read' 'blog-export' '/v1/drive-exports' @(401)
  Case 'file/blog-export.yml/drive-export-ack' 'blog-export' "/v1/drive-exports/$Uuid/acks" @(401) 'POST'
  Case 'file/blog-export.yml/drive-note-read' 'blog-export' '/v1/drive-notes' @(401)
  Case 'file/blog-export.yml/drive-note-ack' 'blog-export' "/v1/drive-notes/$Uuid/acks" @(401) 'POST'
  Case 'file/hermes-otlp.yml/hermes-otlp' 'hermes-otlp' '/v1/traces' @(401) 'POST'
  Case 'file/blog-receiver-otlp.yml/blog-receiver-otlp' 'blog-receiver-otlp' '/v1/metrics' @(401) 'POST'
  # The LLM Wiki; 502 until it runs. The search, the related notes and the links read their body before the bearer.
  Case 'file/wiki.yml/wiki-mcp' 'wiki' '/mcp' @(401) 'POST'
  Case 'file/wiki.yml/wiki-search' 'wiki' '/v1/search' @(422) 'POST'
  Case 'file/wiki.yml/wiki-related' 'wiki' '/v1/related' @(422) 'POST'
  Case 'file/wiki.yml/wiki-evidence' 'wiki' "/v1/evidence/$Uuid/0" @(401)
  Case 'file/wiki.yml/wiki-library-files' 'wiki' '/v1/library/files?name=probe.pdf' @(401) 'POST'
  Case 'file/wiki.yml/wiki-library-files (PUT)' 'wiki' '/v1/library/files?path=probe.pdf' @(401) 'PUT'
  Case 'file/wiki.yml/wiki-library-files (DELETE)' 'wiki' '/v1/library/files?path=probe.pdf' @(401) 'DELETE'
  Case 'file/wiki.yml/wiki-library-links' 'wiki' '/v1/library/links' @(422) 'POST'
  Case 'file/wiki.yml/wiki-library-list' 'wiki' '/v1/library' @(401)
  Case 'wiki/jobs-unrouted' 'wiki' '/v1/jobs' @(404)
)

# HttpClient with redirects off returns 3xx as a response; Invoke-WebRequest
# -MaximumRedirection 0 throws on them. Default certificate validation stays on.
$Handler = [System.Net.Http.HttpClientHandler]::new()
$Handler.AllowAutoRedirect = $false
$Client = [System.Net.Http.HttpClient]::new($Handler)
$Client.Timeout = [TimeSpan]::FromSeconds(20)

$Rows = foreach ($c in $Cases) {
  $ip = (Resolve-DnsName $c.Host -Type A -ErrorAction SilentlyContinue | Where-Object Type -eq 'A').IPAddress -join ','
  $code = ''; $loc = ''
  try {
    $msg = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::new($c.Method), "https://$($c.Host)$($c.Path)")
    foreach ($k in $c.Headers.Keys) { [void]$msg.Headers.TryAddWithoutValidation($k, [string]$c.Headers[$k]) }
    if ($c.Method -eq 'POST') { $msg.Content = [System.Net.Http.StringContent]::new('{}', [Text.Encoding]::UTF8, 'application/json') }
    $resp = $Client.SendAsync($msg).GetAwaiter().GetResult()
    $code = [int]$resp.StatusCode; $loc = [string]$resp.Headers.Location
  } catch { $code = 'ERR:' + $_.Exception.GetBaseException().GetType().Name }
  $ok = ($ip -eq $A) -and ($c.Expect -contains $code) -and (-not $c.Location -or $loc -like "*$($c.Location)*")
  [pscustomobject]@{ Id = $c.Id; Url = "$($c.Method) https://$($c.Host)$($c.Path)"; DnsA = $ip
    Status = $code; Location = ($loc -split '\?')[0]; Expect = ($c.Expect -join '/'); Verdict = $(if ($ok) { 'PASS' } else { 'FAIL' }) }
}

# DNS: no IPv6 answer for the zone, no recursion for other names.
$aaaa = @(Resolve-DnsName "grafana.$Zone" -Type AAAA -ErrorAction SilentlyContinue | Where-Object Type -eq 'AAAA').Count
$Rows += [pscustomobject]@{ Id = 'dns/aaaa'; Url = "AAAA grafana.$Zone"; DnsA = ''; Status = "$aaaa answers"; Location = ''; Expect = '0'; Verdict = $(if ($aaaa -eq 0) { 'PASS' } else { 'FAIL' }) }
$rec = $null; try { $rec = Resolve-DnsName example.com -Server $A -DnsOnly -ErrorAction Stop } catch {}
$Rows += [pscustomobject]@{ Id = 'dns/no-recursion'; Url = "example.com @$A"; DnsA = ''; Status = $(if ($rec) { 'answered' } else { 'refused' }); Location = ''; Expect = 'refused'; Verdict = $(if ($rec) { 'FAIL' } else { 'PASS' }) }

# Direct ports on A: only 80 and 443 are open to B.
$Open = @(80, 443)
foreach ($p in 80, 443, 3100, 3200, 4317, 4318, 4322, 26379, 5432, 25432, 25433, 6379, 6333, 8082, 8200, 9090, 9200) {
  $t = Test-NetConnection $A -Port $p -InformationLevel Quiet -WarningAction SilentlyContinue
  $want = $Open -contains $p
  $Rows += [pscustomobject]@{ Id = "port/$p"; Url = "tcp $A`:$p"; DnsA = ''; Status = $t; Location = ''; Expect = $want; Verdict = $(if ($t -eq $want) { 'PASS' } else { 'FAIL' }) }
}

$Rows | Format-Table Verdict, Id, DnsA, Status, Expect, Location -AutoSize -Wrap
$Rows | Export-Csv -Encoding utf8 hy-home-b-acceptance.csv
$Rows | Where-Object Verdict -eq 'FAIL' | Format-List Id, Url, DnsA, Status, Expect, Location
"{0} PASS, {1} FAIL" -f @($Rows | Where-Object Verdict -eq 'PASS').Count, @($Rows | Where-Object Verdict -eq 'FAIL').Count
