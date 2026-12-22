export function generate(raw, format='xml') {
 const urls=[...new Set(raw.split(/\r?\n/).map(s=>s.trim()).filter(Boolean).map(s=>{const u=new URL(s);if(!['http:','https:'].includes(u.protocol)||u.username||u.password||u.hash)throw Error('Use HTTP(S) URLs without credentials or fragments');return u.href}))];
 if(!urls.length||urls.length>50000)throw Error('Enter 1 to 50,000 URLs');
 const origin=new URL(urls[0]).origin;if(urls.some(u=>new URL(u).origin!==origin))throw Error('All URLs must share one origin');
 const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 let out;if(format==='xml')out='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+urls.map(u=>'  <url><loc>'+esc(u)+'</loc></url>').join('\n')+'\n</urlset>\n';
 else if(format==='html')out='<!doctype html><html lang="en"><meta charset="utf-8"><title>Sitemap</title><h1>Sitemap</h1><ul>'+urls.map(u=>'<li><a href="'+esc(u)+'">'+esc(u)+'</a></li>').join('')+'</ul></html>';
 else if(format==='csv')out='url\r\n'+urls.map(u=>'"'+u.replace(/"/g,'""')+'"').join('\r\n');else throw Error('Unknown format');
 if(new TextEncoder().encode(out).length>52428800)throw Error('Output exceeds 50 MiB');return {count:urls.length,output:out};
}
