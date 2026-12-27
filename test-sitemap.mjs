import {test} from 'node:test';
import assert from 'node:assert/strict';
import {generate} from './sitemap.mjs';
import {advanced} from './sitemap-media.mjs';

for (const format of ['xml','html','csv']) test(format+' export',()=>{
  const result=generate('https://example.com/\nhttps://example.com/a?x=1&y=2\nhttps://example.com/',format);
  assert.equal(result.count,2);
  assert.match(result.output,format==='csv'?/&y=2/:/&amp;y=2/);
});
test('index export',()=>{
  const result=advanced('index',JSON.stringify(['https://example.com/sitemap.xml']));
  assert.match(result.output,/<sitemapindex/);
});
test('image export',()=>{
  assert.match(advanced('image',JSON.stringify([{loc:'https://example.com/',images:['https://example.com/photo.jpg']}])).output,/<image:loc>/);
});
test('video export',()=>{
  assert.match(advanced('video',JSON.stringify([{loc:'https://example.com/',videos:[{thumbnail_loc:'https://example.com/thumb.jpg',title:'Demo & example',description:'Demo',content_loc:'https://example.com/video.mp4'}]}])).output,/<video:title>Demo &amp; example/);
});
test('invalid inputs fail closed',()=>{
  assert.throws(()=>generate('javascript:alert(1)'));
  assert.throws(()=>generate('https://example.com/\nhttps://else.example/'));
  assert.throws(()=>advanced('video',JSON.stringify([{loc:'https://example.com/',videos:[{content_loc:'https://example.com/video.mp4'}]}])));
});
