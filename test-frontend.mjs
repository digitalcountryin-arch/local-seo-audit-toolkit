import {test} from 'node:test';
import assert from 'node:assert/strict';

test('cloud frontend health, token, progress, result, image export',async()=>{
  const elements = new Map();
  const calls = [];
  let polls=0;
  const make = id => ({value:'',hidden:true,disabled:true,textContent:'',
    options:[{value:'30'},{value:'50'}],dispatchEvent(){},click(){calls.push(id);}});
  globalThis.document={
    getElementById(id){if(!elements.has(id))elements.set(id,make(id));return elements.get(id);},
    querySelector(){return {content:'https://api.example.com'};}
  };
  globalThis.location={origin:'https://digitalcountryin-arch.github.io',protocol:'https:',hostname:'digitalcountryin-arch.github.io'};
  globalThis.window={prompt:()=> 'test-token'};
  const data={urls:['https://example.com/'],pages:[{url:'https://example.com/',included:true,images:['https://example.com/photo.jpg'],videos:[]}],truncated:false};
  const requests=[];
  globalThis.fetch=async (url,options)=>{
    requests.push({url,options});
    if(url.endsWith('/api/config'))return Response.json({crawler:'enabled'});
    assert.equal(options.headers.Authorization,'Bearer test-token');
    if(url.endsWith('/api/crawl'))return Response.json({job:'test-job'},{status:202});
    polls++;
    return Response.json(polls===1?{status:'running',scanned:1,discovered:2}:{status:'complete',result:data});
  };
  await import('./sitemap-auto.mjs');
  await new Promise(r=>setImmediate(r));
  const $=id=>document.getElementById(id);
  assert.equal($('crawl').disabled,false);
  assert.equal($('limit').options[1].disabled,true);
  $('domain').value='https://example.com/';
  $('limit').value='30';
  const crawl=$('crawl').onclick();
  await new Promise(r=>setTimeout(r,1200));
  assert.match($('crawl-note').textContent,/Scanned 1 pages/);
  await crawl;
  assert.equal($('urls').value,'https://example.com/');
  assert.equal($('crawl-report').hidden,false);
  assert.match($('crawl-data').textContent,/photo.jpg/);
  $('crawl-images').onclick();
  assert.equal($('format').value,'image');
  assert.deepEqual(JSON.parse($('urls').value),[{loc:data.urls[0],images:data.pages[0].images}]);
  assert.equal(requests[1].options.credentials,'omit');
  assert.equal(calls.filter(x=>x==='generate').length,2);
});
