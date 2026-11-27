const E=require(require('path').join(__dirname,'..','docs','fbcheck.js'));
const caps=JSON.parse(require('fs').readFileSync(0,'utf8'));
console.log(JSON.stringify(caps.map(c=>E.check(c.caption,{ai:c.ai,signature:c.sig,placement:'reel'}).items.map(f=>f.id).sort())));
