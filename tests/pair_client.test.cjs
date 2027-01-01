const test=require('node:test'),assert=require('node:assert/strict');
const core=require('../src/quillgrain/web_pairwise/app.js');
if(!globalThis.crypto)globalThis.crypto=require('node:crypto').webcrypto;
test('optional resemblance can be cleared before commit, including after reload',
  {skip:!process.env.QG_JSDOM_DIR}, async()=>{
    const {JSDOM}=require(process.env.QG_JSDOM_DIR);
    const fs=require('node:fs'),path=require('node:path');
    const asset=name=>fs.readFileSync(path.join(__dirname,'../src/quillgrain/web_pairwise',name),'utf8');
    const b=bundle();
    delete b.digest;
    b.digest=await core.hash(b);
    const dom=new JSDOM(asset('index.html'),{url:'https://demo.invalid/',runScripts:'outside-only'});
    const w=dom.window,d=w.document;
    try {
      Object.defineProperty(w,'crypto',{value:globalThis.crypto});
      w.TextEncoder=TextEncoder;
      w.fetch=async()=>({ok:true,json:async()=>b});
      w.eval(asset('app.js'));
      for(let i=0;i<100&&!d.querySelector('.intro .primary');i++)
        await new Promise(resolve=>setTimeout(resolve,10));
      d.querySelector('.intro .primary').click();
      const saved=()=>core.validateProgress(b,JSON.parse(w.localStorage.getItem('ink-duel-pair-v2:synthetic')));
      d.querySelector('[name=clarity][value=left]').click();
      d.querySelector('[name=resemblance][value=unknown]').click();
      assert.equal(saved().draft.votes.resemblance,'unknown');
      d.querySelector('fieldset button').click();
      assert.equal(d.querySelector('[name=resemblance]:checked'),null);
      assert.deepEqual(saved().draft.votes,{clarity:'left'});
    } finally {w.close();}
});
function bundle(){return {schema_version:'duel.pair-blind/v2',session_id:'synthetic',mode:'synthetic',language:'ru',rubric_version:'ru-pair-v2',digest:'synthetic-digest',cases:Array.from({length:30},(_,i)=>({id:`c${i}`,purpose:'Synthetic fixture',meaning:[{entity:'A',relation:'is',value:'B',modality:'asserted'}],identical:false,cards:[{id:`l${i}`,label:'A',text:'Left'},{id:`r${i}`,label:'C',text:'Right'}]}))};}
test('all 30 rounds, draft reload, repeated guesses, ties and abstentions',()=>{const b=core.checkBundle(bundle());let p=core.empty(b);for(const c of b.cases){p.draft=core.draft(c);p.draft.votes={vividness:'left',naturalness:'tie',clarity:'right',conciseness:'left',fidelity:'unknown'};p.draft.guesses=Object.fromEntries(c.cards.map(v=>[v.id,'COMMON']));p=core.validateProgress(b,JSON.parse(JSON.stringify(p)));core.commit(b,p,'fixture');}assert.equal(p.rounds.length,30);assert.equal(p.draft,null);assert.throws(()=>core.commit(b,p));});
test('no default votes; numeric ratings and wrong-session imports rejected',()=>{const b=bundle(),p=core.empty(b);p.draft=core.draft(b.cases[0]);assert.throws(()=>core.commit(b,p),/пяти критериев/);p.draft.votes.vividness=3;assert.throws(()=>core.validateProgress(b,p));p.draft=null;p.bundle_digest='other';assert.throws(()=>core.validateProgress(b,p),/другому набору/);});
test('identical prose cannot produce an exclusive win',()=>{const b=bundle();b.cases[0].cards[1].text='Left';b.cases[0].identical=true;core.checkBundle(b);const p=core.empty(b);p.draft=core.draft(b.cases[0]);p.draft.votes=Object.fromEntries(core.AXES.map(a=>[a,'left']));assert.throws(()=>core.commit(b,p),/Одинаковые/);p.draft.votes=Object.fromEntries(core.AXES.map(a=>[a,'tie']));core.commit(b,p,'fixture');});
test('canonical UTF-8 hash agrees with Python for sorted numeric keys',async()=>{const x={'2':'кириллица','1':null,'-1':true};const expected=require('node:crypto').createHash('sha256').update('{"-1":true,"1":null,"2":"кириллица"}\n').digest('hex');assert.equal(await core.hash(x),expected);});
