export function advanced(kind,raw){
if(raw.length>52428800)throw Error('Input too large');
const entries=JSON.parse(raw);if(!['index','image','video'].includes(kind)||!Array.isArray(entries)||!entries.length||entries.length>50000)throw Error('Invalid entries');
const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
const url=s=>{if(typeof s!=='string'||s.length>=2048||/\s/.test(s))throw Error('Invalid URL');const u=new URL(s);if(!['http:','https:'].includes(u.protocol)||u.username||u.password||u.hash)throw Error('Invalid URL');return u.href};
const el=(k,v)=>'<'+k+'>'+esc(v)+'</'+k+'>';
const seen=new Set();let origin;const root=kind==='index'?'sitemapindex':'urlset';const ns=kind==='image'?' xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"':kind==='video'?' xmlns:video="http://www.google.com/schemas/sitemap-video/1.1"':'';
const rows=entries.map(e=>{const loc=url(kind==='index'?e:e.loc);origin??=new URL(loc).origin;if(origin!==new URL(loc).origin||seen.has(loc))throw Error('Use unique page URLs from one origin');seen.add(loc);let body=el('loc',loc);
if(kind==='image'){if(!Array.isArray(e.images)||!e.images.length||e.images.length>1000)throw Error('Expected 1-1000 images');body+=[...new Set(e.images.map(url))].map(i=>'<image:image>'+el('image:loc',i)+'</image:image>').join('')}
if(kind==='video'){if(!Array.isArray(e.videos)||!e.videos.length)throw Error('Expected videos');for(const v of e.videos){let b=el('video:thumbnail_loc',url(v.thumbnail_loc));for(const f of ['title','description']){const s=v[f];if(typeof s!=='string'||!s.trim()||s.length>(f==='title'?100:2048)||/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(s))throw Error('Invalid video metadata');b+=el('video:'+f,s)}if(!v.content_loc&&!v.player_loc)throw Error('Video URL required');for(const f of ['content_loc','player_loc'])if(v[f])b+=el('video:'+f,url(v[f]));body+='<video:video>'+b+'</video:video>'}}
const tag=kind==='index'?'sitemap':'url';return '<'+tag+'>'+body+'</'+tag+'>'});
const output='<?xml version="1.0" encoding="UTF-8"?>\n<'+root+' xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'+ns+'>\n'+rows.join('\n')+'\n</'+root+'>';
if(new TextEncoder().encode(output).length>52428800)throw Error('Output too large');return {count:entries.length,output};
}