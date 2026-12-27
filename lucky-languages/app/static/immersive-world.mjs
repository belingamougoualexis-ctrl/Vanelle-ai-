import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";
import { OrbitControls } from "https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/controls/OrbitControls.js";

const WORLDS = {
 classroom:{title:"La salle de classe",eyebrow:"MISSION 01 · RENCONTRE",goal:"Présente-toi, salue un camarade et trouve les objets de la salle.",words:[["hello","bonjour"],["teacher","professeur"],["book","livre"],["chair","chaise"]],dialogue:[["Teacher","Welcome. What is your name?"],["Learner","My name is Amina."],["Teacher","Where are you from?"],["Learner","I am from Cameroon."]],color:0x5c77a8},
 cafe:{title:"Le café du quartier",eyebrow:"MISSION 02 · COMMANDER",goal:"Entre dans le café, choisis une boisson et passe une commande polie.",words:[["menu","carte"],["water","eau"],["coffee","café"],["bill","addition"]],dialogue:[["Server","Good morning. What would you like?"],["Learner","I'd like a coffee, please."],["Server","Anything else?"],["Learner","A glass of water, please."]],color:0xc58b55},
 market:{title:"Le marché vivant",eyebrow:"MISSION 03 · ACHETER",goal:"Repère les fruits, demande une quantité et vérifie le prix.",words:[["mango","mangue"],["tomato","tomate"],["a kilo of","un kilo de"],["how much","combien"]],dialogue:[["Seller","Good morning. What do you need?"],["Learner","A kilo of tomatoes, please."],["Seller","Anything else?"],["Learner","Three mangoes. How much is it?"]],color:0x6b9a70},
 city:{title:"Les rues de la ville",eyebrow:"MISSION 04 · S'ORIENTER",goal:"Trouve la pharmacie en suivant les indications et les panneaux.",words:[["straight ahead","tout droit"],["turn left","tournez à gauche"],["opposite","en face de"],["station","gare"]],dialogue:[["Visitor","Excuse me, where is the pharmacy?"],["Local","Go straight ahead."],["Visitor","Then?"],["Local","Turn left. It is opposite the bank."]],color:0x6c87a5},
 hotel:{title:"La réception de l'hôtel",eyebrow:"MISSION 05 · RÉSERVER",goal:"Confirme une réservation, le nombre de nuits et l'heure de départ.",words:[["reservation","réservation"],["room","chambre"],["breakfast","petit-déjeuner"],["check-out","départ"]],dialogue:[["Receptionist","Do you have a reservation?"],["Learner","Yes, for two nights."],["Receptionist","Is breakfast included?"],["Learner","Could you tell me the check-out time?"]],color:0xb69a76},
 station:{title:"La gare centrale",eyebrow:"MISSION 06 · DEMANDER DE L'AIDE",goal:"Explique un problème et demande au personnel où obtenir de l'aide.",words:[["platform","quai"],["ticket","billet"],["lost","perdu"],["help desk","accueil"]],dialogue:[["Staff","Can I help you?"],["Learner","I've lost my bag."],["Staff","Can you describe it?"],["Learner","It is black. It has my phone inside."]],color:0x71859a}
};

let active = null;
function el(tag, cls, text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
function material(color,roughness=.8){return new THREE.MeshStandardMaterial({color,roughness,metalness:.03})}
function box(parent,x,y,z,w,h,d,color,opts={}){const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),material(color,opts.roughness??.82));m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m}
function cylinder(parent,x,y,z,r1,r2,h,color,segments=24){const m=new THREE.Mesh(new THREE.CylinderGeometry(r1,r2,h,segments),material(color));m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m}
function sphere(parent,x,y,z,r,color){const m=new THREE.Mesh(new THREE.SphereGeometry(r,24,16),material(color));m.position.set(x,y,z);m.castShadow=true;parent.add(m);return m}
function labelTexture(text,bg="#24364a",fg="#fff"){const canvas=document.createElement("canvas");canvas.width=512;canvas.height=128;const ctx=canvas.getContext("2d");ctx.fillStyle=bg;ctx.fillRect(0,0,512,128);ctx.fillStyle=fg;ctx.font="bold 42px system-ui";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(text,256,64,470);const tex=new THREE.CanvasTexture(canvas);tex.colorSpace=THREE.SRGBColorSpace;return tex}
function sign(parent,text,x,y,z,w=2.8,h=.7){const mesh=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:labelTexture(text),side:THREE.DoubleSide}));mesh.position.set(x,y,z);parent.add(mesh)}
function room(scene,wall=0xe8e3d8,floor=0xcabda8){box(scene,0,-.16,0,15,.3,12,floor);box(scene,0,2.5,-6,15,5,.22,wall);box(scene,-7.5,2.5,0,.22,5,12,wall);box(scene,7.5,2.5,0,.22,5,12,wall);box(scene,0,5,0,15,.15,12,0xf6f3ec);const grid=new THREE.GridHelper(15,30,0xb3aa99,0xd8d0c3);grid.position.y=.01;scene.add(grid)}
function plant(scene,x,z){cylinder(scene,x,.55,z,.09,.13,1.1,0x986b48);for(let i=0;i<5;i++){const a=i*Math.PI*2/5;const leaf=sphere(scene,x+Math.cos(a)*.22,1.2+Math.sin(i)*.1,z+Math.sin(a)*.22,.28,0x557d5e);leaf.scale.set(.65,1.5,.65)}}
function buildClassroom(s){room(s);box(s,0,1.9,-5.75,5,1.7,.12,0x35584d);sign(s,"WELCOME TO CLASS",0,2.0,-5.65,3.8,.55);for(let row=0;row<2;row++)for(let col=0;col<3;col++){const x=-4+col*4,z=-1+row*3;box(s,x,.9,z,2.1,.18,1.1,0x9c7654);for(const dx of [-.85,.85])for(const dz of [-.4,.4])box(s,x+dx,.4,z+dz,.12,.8,.12,0x6e5038);box(s,x,1.45,z+1.0,.9,.12,.8,0x56728b);box(s,x,1.85,z+1.35,.9,.8,.12,0x34495e);sphere(s,x,2.45,z+1.35,.34,0xb87f60)}plant(s,-6,-4);plant(s,6,-4)}
function buildCafe(s){room(s,0xe9d9c6,0x9b775e);box(s,0,1.25,-3.8,8,.35,1.1,0x704c37);for(let x=-3;x<=3;x+=2){cylinder(s,x,.25,-3.8,.08,.08,.5,0x49382d);cylinder(s,x,1.65,-3.8,.12,.12,.55,0x4d3024);cylinder(s,x,2.0,-3.8,.4,.4,.12,0xd8b48b);cylinder(s,x,2.1,-3.8,.13,.13,.08,0xf7f1e7)}sign(s,"CAFE · MENU",0,3.0,-5.7,3.4,.75);for(const x of [-3,3]){cylinder(s,x,.8,1.0,.08,.08,1.6,0x79533c);cylinder(s,x,1.65,1.0,.8,.8,.16,0x93694e);for(const dx of [-.5,.5])box(s,x+dx,.35,1.6,.12,.7,.12,0x79533c)}plant(s,-6,3)}
function buildMarket(s){room(s,0xe4dcc6,0xb59a78);for(const x of [-4,0,4]){box(s,x,1.4,-2.5,2.8,.22,2.4,0x815a3f);for(const dx of [-1,1])box(s,x+dx,.75,-2.5,.12,1.3,.12,0x68462f);box(s,x,2.35,-2.5,3.2,.12,2.7,0x9a6544);for(let i=0;i<8;i++){const xx=x-1.1+(i%4)*.72,zz=-3.15+Math.floor(i/4)*1.1;sphere(s,xx,1.85,zz,.27,[0xe9a13e,0xd35b48,0x6b9b54,0xf0c95d][i%4])}}sign(s,"FRESH MARKET",0,3.25,-5.7,3.8,.7);plant(s,6,3)}
function buildCity(s){box(s,0,-.2,0,22,.35,16,0x9d9b93);box(s,0,.02,0,4,.05,16,0x46494c);for(const [x,z,c] of [[-7,-4,0xd7b99a],[-7,3,0xe2d5bf],[7,-4,0xb9c5c7],[7,3,0xd6c6ad]]){box(s,x,2,z,4,4,4,c);for(let y=1;y<4;y+=1.3)for(let dx=-1;dx<=1;dx+=2)box(s,x+dx,y,z+2.04,.55,.65,.05,0x7192a8);box(s,x,4.1,z,4,.18,4,0x6b6257)}for(let i=-7;i<=7;i+=2)box(s,i,.06,0,.08,.02,16,0xe6dfc9);box(s,0,.2,-5,1.6,.12,1.1,0xf1f0e9);box(s,0,1.2,-5,.15,2.0,.15,0x344c61);sign(s,"PHARMACY →",0,2.4,-5,2.6,.6);plant(s,-9,6);plant(s,9,6)}
function buildHotel(s){room(s,0xe5d9c9,0x927c69);box(s,0,1.5,-4.5,8,.3,1.2,0x6f5545);box(s,0,2.6,-5,7,1.7,.15,0x35584d);sign(s,"GRAND HOTEL · RECEPTION",0,2.65,-4.88,5.4,.7);for(const x of [-2,0,2]){box(s,x,1.0,-2.4,1.2,.1,.8,0xb28d65);box(s,x,.55,-2.4,.1,1,.1,0x73553f)}box(s,4,.5,1,1.2,.9,.65,0x6a5544);box(s,4,1.2,1,1.2,.5,.65,0xb58c58);plant(s,-6,3)}
function buildStation(s){room(s,0xd8e0e2,0x9ca8aa);box(s,0,3.8,-5.7,8,1.1,.2,0x2c465e);sign(s,"CENTRAL STATION",0,3.8,-5.55,5.4,.8);box(s,0,.1,0,3,.12,12,0x4b5053);for(const x of [-5,5]){box(s,x,2,-4,2,4,2,0xa5afb1);box(s,x,4.1,-4,2,.2,2,0x4e6273)}box(s,-3,1,1,2.2,.3,1.1,0x6e7c87);for(const x of [-3,-2])cylinder(s,x,.5,1,.06,.06,.8,0x4e5962);sign(s,"INFORMATION",3,2.8,-4.9,3.0,.7)}
function mount(container,options={}){
 if(active?.renderer){active.renderer.setAnimationLoop(null);active.resizeObserver?.disconnect();active.renderer.dispose();active.controls.dispose();active=null}
 container.innerHTML="";
 const wrap=el("div","world-shell"),head=el("div","world-heading"),tag=el("span","world-kicker","LEARNING WORLDS · 3D INTERACTIVE"),title=el("h2","","Choisis ton environnement"),intro=el("p","","Explore un lieu, écoute le dialogue, apprends le vocabulaire et accomplis une mission. Fais glisser pour tourner la caméra, utilise la molette pour zoomer et touche les anneaux lumineux pour découvrir les objets et leur vocabulaire.");head.append(tag,title,intro);
 const chooser=el("div","world-chooser");
 const stage=el("div","world-stage"),canvasHost=el("div","world-canvas"),hud=el("div","world-hud"),sceneTitle=el("strong","",""),sceneMission=el("span","","");hud.append(sceneTitle,sceneMission);stage.append(canvasHost,hud);
 const side=el("aside","world-side"),goal=el("section","world-card"),goalTitle=el("h3","","Ta mission"),goalText=el("p",""),wordTitle=el("h3","","Vocabulaire essentiel"),words=el("div","world-words"),dialogueTitle=el("h3","","Dialogue guidé"),dialogue=el("div","world-dialogue"),mission=el("button","world-complete","Mission accomplie"),status=el("p","world-status","Choisis une scène pour commencer.");goal.append(goalTitle,goalText,wordTitle,words,dialogueTitle,dialogue,mission,status);side.append(goal);
 const layout=el("div","world-layout");layout.append(stage,side);wrap.append(head,chooser,layout);container.append(wrap);
 let renderer,scene,camera,controls,group,resizeObserver;
 const completed=new Set(Array.isArray(options.completed)?options.completed:[]);
 const hotspots={
  classroom:[[-4,1.8,-1,"book","livre"],[0,1.8,-1,"board","tableau"],[4,1.8,-1,"chair","chaise"]],
  cafe:[[-3,2.4,-3.8,"menu","carte"],[0,2.3,-3.8,"coffee","café"],[3,2.3,-3.8,"cup","tasse"]],
  market:[[-4,2.2,-2.5,"mango","mangue"],[0,2.2,-2.5,"tomato","tomate"],[4,2.2,-2.5,"basket","panier"]],
  city:[[-7,2.5,-4,"street","rue"],[0,2.7,-5,"sign","panneau"],[7,2.5,3,"building","bâtiment"]],
  hotel:[[-2,1.8,-4.5,"reception","réception"],[0,2.9,-5,"key","clé"],[4,1.8,1,"luggage","bagage"]],
  station:[[-5,2.2,-4,"platform","quai"],[0,4.6,-5.7,"clock","horloge"],[3,2.8,-4.9,"help desk","accueil"]]
 };
 const keys=Object.keys(WORLDS);
 function load(key){
  const data=WORLDS[key];if(!data)return;
  chooser.querySelectorAll("button").forEach(b=>{b.classList.toggle("active",b.dataset.key===key)});
  sceneTitle.textContent=data.title;sceneMission.textContent=data.goal;goalText.textContent=data.goal;
  words.innerHTML="";data.words.forEach(([a,b])=>{const chip=el("div","world-word");chip.append(el("strong","",a),el("span","",b));words.append(chip)});
  dialogue.innerHTML="";data.dialogue.forEach(([speaker,line])=>{const item=el("div","world-line");item.append(el("b","",speaker),el("p","",line));dialogue.append(item)});
  mission.onclick=async()=>{
   if(completed.has(key)){status.textContent="Mission déjà enregistrée dans ton compte.";status.classList.add("done");return}
   if(typeof options.onComplete!=="function"){status.textContent="Connecte-toi pour enregistrer cette mission.";status.classList.remove("done");return}
   mission.disabled=true;status.textContent="Enregistrement de ta progression…";status.classList.remove("done");
   try{await options.onComplete(key);completed.add(key);status.textContent="Mission enregistrée dans ton compte.";status.classList.add("done")}
   catch(error){status.textContent=error?.message||"Impossible d’enregistrer la mission. Réessaie.";status.classList.remove("done")}
   finally{mission.disabled=false}
  };
  if(group)scene.remove(group);group=new THREE.Group();scene.add(group);
  if(key==="classroom")buildClassroom(group);if(key==="cafe")buildCafe(group);if(key==="market")buildMarket(group);if(key==="city")buildCity(group);if(key==="hotel")buildHotel(group);if(key==="station")buildStation(group);
  hotspots[key].forEach(([x,y,z,label,translation])=>{
   const marker=new THREE.Mesh(new THREE.TorusGeometry(.34,.055,8,24),new THREE.MeshStandardMaterial({color:0x36c9a7,emissive:0x075b49,emissiveIntensity:.55,roughness:.35}));
   marker.position.set(x,y,z);marker.userData={vocab:true,label,translation};group.add(marker);
  });
  controls.target.set(0,1.25,0);controls.update();status.classList.toggle("done",completed.has(key));status.textContent=completed.has(key)?"Mission déjà enregistrée dans ton compte.":"Mission prête. Explore la scène puis entraîne-toi à dire les répliques.";
 }
 try{
  scene=new THREE.Scene();scene.background=new THREE.Color(0xece8df);scene.fog=new THREE.Fog(0xece8df,18,38);
  camera=new THREE.PerspectiveCamera(42,1,.1,100);camera.position.set(10,8,13);
  const compactDevice=window.matchMedia("(max-width: 700px)").matches;renderer=new THREE.WebGLRenderer({antialias:!compactDevice,alpha:false,powerPreference:"high-performance"});renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,compactDevice?1.5:2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;canvasHost.append(renderer.domElement);
  scene.add(new THREE.HemisphereLight(0xffffff,0x877e70,2.0));const sun=new THREE.DirectionalLight(0xfff0d7,3.0);sun.position.set(-6,12,8);sun.castShadow=true;sun.shadow.mapSize.set(compactDevice?1024:2048,compactDevice?1024:2048);scene.add(sun);
  const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
  renderer.domElement.addEventListener("pointerdown",event=>{
   const rect=renderer.domElement.getBoundingClientRect();
   pointer.x=((event.clientX-rect.left)/rect.width)*2-1;
   pointer.y=-((event.clientY-rect.top)/rect.height)*2+1;
   raycaster.setFromCamera(pointer,camera);
   const hit=raycaster.intersectObjects(group?.children||[],true).find(item=>item.object.userData?.vocab);
   if(hit){const word=hit.object.userData;status.textContent="Objet sélectionné : "+word.label+" — "+word.translation+". Répète le mot puis réutilise-le dans le dialogue.";status.classList.remove("done")}
  });
  controls=new OrbitControls(camera,renderer.domElement);controls.target.set(0,1.2,0);controls.enableDamping=true;controls.dampingFactor=.06;controls.maxPolarAngle=Math.PI*.49;controls.minDistance=7;controls.maxDistance=27;
  resizeObserver=new ResizeObserver(()=>{const w=Math.max(1,canvasHost.clientWidth),h=Math.max(1,canvasHost.clientHeight);camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false)});resizeObserver.observe(canvasHost);
  renderer.setAnimationLoop(()=>{controls.update();renderer.render(scene,camera)});
  keys.forEach(key=>{const b=el("button","world-choice",WORLDS[key].title);b.type="button";b.dataset.key=key;b.onclick=()=>load(key);chooser.append(b)});
  load("classroom");active={renderer,controls,resizeObserver,scene,select:load};
 }catch(error){canvasHost.innerHTML="";const fallback=el("div","world-fallback");fallback.append(el("h3","","Affichage 3D indisponible"),el("p","","Ce navigateur ou cet appareil ne fournit pas actuellement WebGL. Essaie un navigateur compatible et active l’accélération graphique. Les objectifs, dialogues et mots-clés restent disponibles ci-contre."));canvasHost.append(fallback);chooser.querySelectorAll("button").forEach(b=>b.disabled=true);console.error("Immersive world failed to initialize",error)}
}
window.LuckyImmersiveWorld={mount,select:(key)=>active?.select?.(key)};
