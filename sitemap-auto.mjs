const $ = id => document.getElementById(id);
const local = location.origin === 'http://127.0.0.1:8765';
const pages = location.origin === 'https://digitalcountryin-arch.github.io';
const api = pages ? document.querySelector('meta[name="crawler-api"]').content.replace(/\/$/,'') : '';
let result = null;
let cloudEnabled = false;
async function json(path, options = {}) {
  const response = await fetch(api + path, {
    credentials: 'omit', cache: 'no-store',
    signal: AbortSignal.timeout(15000), ...options
  });
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'Crawler request failed');
  return data;
}
function populate(raw, format) {
  $('urls').value = raw;
  $('format').value = format;
  $('urls').dispatchEvent(new Event('input'));
  if (raw) $('generate').click();
}
function showResult(data) {
  result = data;
  populate(data.urls.join('\n'), 'xml');
  $('crawl-report').hidden = !Array.isArray(data.pages);
  $('crawl-data').textContent = JSON.stringify(data, null, 2);
  $('crawl-images').disabled = !data.pages?.some(p => p.included && p.images?.length);
  $('crawl-note').textContent = data.urls.length + ' eligible URLs found. ' +
    (data.truncated ? 'Limit or time budget reached; results are partial.' : 'Results are bounded, not guaranteed exhaustive.');
}
$('crawl-urls').onclick = () => { if (result) populate(result.urls.join('\n'), 'xml'); };
$('crawl-images').onclick = () => {
  if (!result) return;
  const entries = result.pages.filter(p => p.included && p.images?.length)
    .map(p => ({loc:p.url, images:p.images}));
  if (entries.length) populate(JSON.stringify(entries, null, 2), 'image');
};
$('crawl-json').onclick = () => {
  if (!result) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
  const link = document.createElement('a'); link.href = url; link.download = 'crawl-report.json'; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
async function configure() {
  if (local) {
    $('crawl-note').textContent = 'Enter an authorized website. Crawling may take several minutes.';
    $('crawl').disabled = false;
    return;
  }
  if (pages || location.protocol === 'https:' || location.hostname === '127.0.0.1') {
    try {
      const config = await json('/api/config');
      cloudEnabled = config.crawler === 'enabled';
    } catch (_) { /* Manual exports remain available. */ }
  }
  $('crawl-note').textContent = cloudEnabled
    ? 'Cloud crawl requires an operator access token and an authorized public HTTPS website (up to 30 pages).'
    : 'Cloud crawler unavailable or disabled. Manual exports and the trusted local Python server remain available.';
  $('crawl').disabled = !cloudEnabled;
  if (cloudEnabled) for (const option of $('limit').options) option.disabled = Number(option.value)>30;
}
$('crawl').onclick = async () => {
  if (!local && !cloudEnabled) return;
  const token = local ? null : window.prompt('Enter your crawler access token (never saved)');
  if (!local && !token) return;
  $('crawl').disabled = true;
  result = null;
  $('crawl-report').hidden = true;
  $('crawl-note').textContent = 'Crawling website…';
  try {
    const body = JSON.stringify({url:$('domain').value,limit:Number($('limit').value)});
    if (local) {
      const session = await json('/api/session');
      showResult(await json('/api/crawl',{method:'POST',headers:{'Content-Type':'application/json','X-Local-Token':session.token},body,
        // Trusted local server uses a synchronous crawl.
        signal: AbortSignal.timeout(300000)}));
    } else {
      const headers = {'Content-Type':'application/json',Authorization:'Bearer '+token};
      const {job} = await json('/api/crawl',{method:'POST',headers,body});
      const deadline = Date.now()+120000;
      while (Date.now()<deadline) {
        await new Promise(resolve => setTimeout(resolve,1000));
        const data = await json('/api/jobs/'+encodeURIComponent(job),{headers});
        if (data.status==='failed') throw Error(data.error);
        if (data.status==='complete') { showResult(data.result); return; }
        $('crawl-note').textContent = 'Scanned '+data.scanned+' pages · Discovered '+data.discovered+' URLs';
      }
      throw Error('Polling timed out. The server may still be finishing the crawl.');
    }
  } catch (error) { $('crawl-note').textContent = error.message; }
  finally { $('crawl').disabled = false; }
};
configure();
