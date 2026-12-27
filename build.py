"""Builds "Minecraft +.mcaddon". Run:  py build.py    Put your own .gif/.mp4 (plus same-name .ogg/.wav) in my_reels/ first to add reels."""
import json, os, shutil, sys, zipfile, uuid, math
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/src')
import numpy as np
from PIL import Image, ImageDraw
import models as mo, render as rd, media
from config import *
OUT=HERE+'/build'; BP=OUT+'/MinecraftPlus_BP'; RP=OUT+'/MinecraftPlus_RP'
vf=HERE+'/src/version.json'; VER=json.load(open(vf)) if os.path.exists(vf) else [1,0,0]
if '--bump' in sys.argv: VER[2]+=1
json.dump(VER,open(vf,'w'))
shutil.rmtree(OUT,ignore_errors=True)
def w(p,d):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w',encoding='utf-8',newline='\n') as f: f.write(d if isinstance(d,str) else json.dumps(d,indent=1,ensure_ascii=False))
def img(p,im): os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p)
uid=lambda n:str(uuid.uuid5(uuid.UUID('6b1f1c1e-0d5e-4e6e-9a51-3a1f2b7c9d10'),n))
ENG=[1,26,70]
# ---------- manifests
desc='Guns, a tank, a jeep, a helicopter, wireless redstone linkers and a phone with reels.'
def man(kind,mods,deps): return {'format_version':2,'header':{'name':'Minecraft +','description':desc+(' (Resources)' if kind=='rp' else ' (Behaviors)'),'uuid':uid(kind),'version':VER,'min_engine_version':ENG},'modules':mods,'dependencies':deps}
w(BP+'/manifest.json',man('bp',[{'type':'data','uuid':uid('bpd'),'version':VER},{'type':'script','language':'javascript','entry':'scripts/main.js','uuid':uid('bps'),'version':VER}],
  [{'uuid':uid('rp'),'version':VER},{'module_name':'@minecraft/server','version':'2.12.0'},{'module_name':'@minecraft/server-ui','version':'2.4.0'}]))
w(RP+'/manifest.json',man('rp',[{'type':'resources','uuid':uid('rpr'),'version':VER}],[{'uuid':uid('bp'),'version':VER}]))
# ---------- shared palette + models
pal=mo.palette(); img(RP+'/textures/mcplus/palette.png',pal); PT=np.array(pal,float)
geos={n:f().json() for n,f in mo.HELD.items()}; vg={n:f().json((9,6)) for n,f in mo.VEH.items()}
router=mo.router_model().json((2,2)); pj={'rocket':mo.proj('rocket','olive',1.2,8).json(),'tank_shell':mo.proj('tank_shell','steel',1.3,7).json(),'grenade_thrown':mo.thrown().json()}
for n,g in {**geos,**vg,**pj}.items(): w(f'{RP}/models/entity/mcplus_{n}.geo.json',g)
w(RP+'/models/blocks/mcplus_wifi_router.geo.json',router)
# ---------- icons
def icon(geo,view,size=64,tex=PT,outline=True):
    q=rd.quads(geo,tex); P=np.concatenate([v for v,_,_ in q]); C=(view[:3,:3]@P.T).T; lo,hi=C.min(0),C.max(0)
    M=view.copy(); M[:3,3]=[-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-hi[2]-50]; im=rd.draw(q,M,size,size,ortho=(size-6)/max(hi[0]-lo[0],hi[1]-lo[1]),ss=3)
    a=np.array(im); a[...,3]=np.where(a[...,3]>110,255,0); 
    m=a[...,3]>0; e=np.zeros_like(m); e[1:]|=m[:-1]; e[:-1]|=m[1:]; e[:,1:]|=m[:,:-1]; e[:,:-1]|=m[:,1:]; a[e&~m]=(18,18,22,255); return Image.fromarray(a)
tilt=lambda y,p,r=0:(lambda M:(M.__setitem__((slice(0,3),slice(0,3)),rd.R(0,0,r)@M[:3,:3]),M)[1])(rd.look(y,p))
icons={n:icon(g,tilt(-78,14,28)) for n,g in geos.items() if n not in('phone','grenade')}
icons['grenade']=icon(geos['grenade'],tilt(-35,15)); icons.update({n+'_item':icon(g,tilt(-140,22)) for n,g in vg.items()})
home=media.home(); hT=np.array(home.convert('RGBA'),float)
icons['phone']=icon(geos['phone'],tilt(165,10,-12),tex={'*':PT,'screen':hT})
m=mo.Model('x').bone('b').tube('steel',0,2,-9,1.7,1).tube('yellow',0,2,-8,1.6,9).tube('orange',0,2,-11.5,1.3,2.6).tube('orange',0,2,-13,.8,1.6); icons['bullet']=icon(m.json(),tilt(-70,15,55))
m=mo.Model('x').bone('b').tube('red',0,2,-8,2.4,9).tube('yellow',0,2,1,2.6,3); icons['shotgun_shell']=icon(m.json(),tilt(-70,15,60))
icons['rocket_item']=icon(pj['rocket'],tilt(-70,15,45)); icons['tank_shell_item']=icon(pj['tank_shell'],tilt(-70,15,60))
for n,i in icons.items(): img(f'{RP}/textures/items/mcplus_{n}.png',i)
w(RP+'/textures/item_texture.json',{'resource_pack_name':'mcplus','texture_name':'atlas.items','texture_data':{'mcplus_'+n:{'textures':'textures/items/mcplus_'+n} for n in icons}})
# ---------- phone app icons
def app(c,fn):
    im=Image.new('RGBA',(32,32)); d=ImageDraw.Draw(im); d.rounded_rectangle((1,1,30,30),7,fill=c); fn(d); return im
W1=(255,255,255)
for n,i in {'reels':app((235,60,110),lambda d:d.polygon([(11,8),(11,24),(24,16)],fill=W1)),'chat':app((70,200,110),lambda d:(d.rounded_rectangle((7,8,25,20),3,fill=W1),d.polygon([(10,20),(16,20),(10,26)],fill=W1))),
  'light':app((250,190,60),lambda d:(d.polygon([(9,8),(23,8),(19,15),(13,15)],fill=W1),d.rectangle((13,15,19,26),fill=W1))),'gps':app((80,150,250),lambda d:(d.ellipse((9,6,23,20),fill=W1),d.polygon([(11,17),(21,17),(16,27)],fill=W1),d.ellipse((13,10,19,16),fill=(80,150,250))))}.items(): img(f'{RP}/textures/mcplus/ui/{n}.png',i)
# ---------- blocks
def linkface(linked,on):
    im=Image.new('RGBA',(16,16),(58,60,70,255)); d=ImageDraw.Draw(im); d.rectangle((0,0,15,15),outline=(32,33,40)); d.rectangle((1,1,14,14),outline=(92,96,110))
    for x,y in((2,2),(13,2),(2,13),(13,13)): im.putpixel((x,y),(170,176,190,255))
    c=(255,60,50) if on else ((60,225,225) if linked else (95,100,112)); k=tuple(v//2 for v in c)
    d.rectangle((3,6,8,10),outline=c); d.rectangle((7,5,12,9),outline=c); d.point([(7,7),(8,8)],fill=k); d.rectangle((6,2,9,3),fill=k); d.rectangle((6,12,9,13),fill=k)
    if on: d.rectangle((6,2,9,3),fill=(255,190,170)); d.rectangle((6,12,9,13),fill=(255,190,170))
    return im
tt={}
for n,a in(('off',(0,0)),('linked',(1,0)),('on',(1,1))): img(f'{RP}/textures/blocks/mcplus_linker_{n}.png',linkface(*a)); tt['mcplus_linker_'+n]={'textures':f'textures/blocks/mcplus_linker_{n}'}
tt['mcplus_palette']={'textures':'textures/mcplus/palette'}
w(RP+'/textures/terrain_texture.json',{'resource_pack_name':'mcplus','texture_name':'atlas.terrain','padding':0,'num_mip_levels':0,'texture_data':tt})
w(RP+'/blocks.json',{'format_version':'1.21.40','mcplus:linker_block':{'sound':'metal'},'mcplus:wifi_router':{'sound':'metal'}})
BF='1.26.70'
def mat(t): return {'minecraft:material_instances':{'*':{'texture':t,'render_method':'opaque'}}}
on="q.block_state('mcplus:powered')"; ln="q.block_state('mcplus:linked')"
w(BP+'/blocks/linker_block.json',{'format_version':BF,'minecraft:block':{'description':{'identifier':'mcplus:linker_block','menu_category':{'category':'items'},'states':{'mcplus:linked':[False,True],'mcplus:powered':[False,True]}},
 'components':{'minecraft:geometry':'minecraft:geometry.full_block',**mat('mcplus_linker_off'),'minecraft:destructible_by_mining':{'base_time_to_destroy':1.2},'minecraft:destructible_by_explosion':{'explosion_resistance':30},'minecraft:movable':{'movement_type':'immovable'},'minecraft:map_color':'#3a3c46'},
 'permutations':[{'condition':f'{ln} && !{on}','components':mat('mcplus_linker_linked')},
  {'condition':on,'components':{**mat('mcplus_linker_on'),'minecraft:light_emission':5,'minecraft:redstone_producer':{'power':15,'strongly_powered_face':'up','connected_faces':['up','down','north','south','east','west']}}}]}})
w(BP+'/blocks/wifi_router.json',{'format_version':BF,'minecraft:block':{'description':{'identifier':'mcplus:wifi_router','menu_category':{'category':'items'},'traits':{'minecraft:placement_direction':{'enabled_states':['minecraft:cardinal_direction'],'y_rotation_offset':180}}},
 'components':{'minecraft:geometry':'geometry.mcplus.wifi_router',**mat('mcplus_palette'),'minecraft:destructible_by_mining':{'base_time_to_destroy':.5},'minecraft:light_emission':4,'mcplus:router':{},
  'minecraft:collision_box':[{'min':[1,0,3],'max':[15,5,13]}],'minecraft:selection_box':{'origin':[-7,0,-5],'size':[14,12,10]},'minecraft:movable':{'movement_type':'popped'}},
 'permutations':[{'condition':f"q.block_state('minecraft:cardinal_direction') == '{d}'",'components':{'minecraft:transformation':{'rotation':[0,r,0]}}} for d,r in(('north',0),('west',90),('south',180),('east',270))]}})
# ---------- items
lang={'pack.name':'Minecraft +','tile.mcplus:linker_block.name':'Linker Block','tile.mcplus:wifi_router.name':'WiFi Router','action.mcplus.ride':'Get in'}
def item(n,name,comp,cat='equipment',stack=1,ic=None):
    lang[f'item.mcplus.{n}']=name
    w(f'{BP}/items/{n}.json',{'format_version':'1.21.120','minecraft:item':{'description':{'identifier':'mcplus:'+n,'menu_category':{'category':cat}},
     'components':{'minecraft:display_name':{'value':f'item.mcplus.{n}'},'minecraft:icon':'mcplus_'+(ic or n),'minecraft:max_stack_size':stack,**comp}}})
for n,g in GUNS.items(): item(n,g['name'],{'minecraft:hand_equipped':True,'minecraft:can_destroy_in_creative':False,**({'minecraft:use_modifiers':{'use_duration':3600,'movement_modifier':.8}} if g['auto'] else {})})
item('grenade','Grenade',{},stack=16); item('linker','Linker',{'mcplus:linker_tool':{},'minecraft:can_destroy_in_creative':False}); item('phone','Phone',{'minecraft:can_destroy_in_creative':False})
for n in('bullet','shotgun_shell','rocket_item','tank_shell_item'): item(n,NAMES[n],{},'items',64)
for n in mo.VEH: item(n+'_item',NAMES[n+'_item'],{'minecraft:entity_placer':{'entity':'mcplus:'+n}})
# ---------- reels
reels=[]; os.makedirs(HERE+'/my_reels',exist_ok=True)
for (name,fn),au in zip(media.REELS,media.reel_audio()): reels.append((name,[fn(i) for i in range(media.N)],au))
reels+=media.user_reels(HERE+'/my_reels')
sd={}
def snd(k,path,**o): sd['mcplus.'+k]={'category':o.pop('cat','player'),'max_distance':o.pop('far',48),'sounds':[{'name':path,**o}]}
os.makedirs(RP+'/sounds/mcplus',exist_ok=True)
for k,a in media.sounds().items():
    media.save(f"{RP}/sounds/mcplus/{k.replace('.','_')}.wav",a); snd(k,'sounds/mcplus/'+k.replace('.','_'),far=96 if k.startswith('gun') else 40)
rc=[]
for n,(name,frames,au) in enumerate(reels):
    for i,f in enumerate(frames): img(f'{RP}/textures/mcplus/reels/{n}/{i}.png',f.quantize(64,dither=0))
    if isinstance(au,str): shutil.copy(au,f'{RP}/sounds/mcplus/reel_{n}{os.path.splitext(au)[1]}')
    elif au is not None: media.save(f'{RP}/sounds/mcplus/reel_{n}.wav',au)
    if au is not None: snd(f'reel_{n}',f'sounds/mcplus/reel_{n}',cat='record')
    rc.append({'name':name,'sound':f'mcplus.reel_{n}','hasSound':au is not None}); item(f'phone_reel_{n}','Phone',{'minecraft:can_destroy_in_creative':False},'none',ic='phone')
img(RP+'/textures/mcplus/phone_home.png',home)
w(RP+'/sounds/sound_definitions.json',{'format_version':'1.20.20','sound_definitions':sd})
# ---------- held models
AIM={'pistol':3.5,'smg':4.6,'rifle':4.7,'shotgun':3.9,'sniper':6.3,'minigun':6,'rocket_launcher':6.2,'grenade':0,'linker':0,'phone':0}
SIGHT_K={'pistol':.85,'smg':.85,'rifle':.9,'shotgun':.9,'sniper':.9,'minigun':.95,'rocket_launcher':.95}
POSE={}
def anims(n):
    gun=n in GUNS; big=n in('minigun','rocket_launcher')
    fp=rd.solve_fp(*((7,-7.5,12) if big else (5.5,-5.6,12)),rot=(0,0,0)); ads=fp
    if gun: ads=rd.solve_fp(0,-AIM[n]*SIGHT_K[n]-(.7 if n!='sniper' else 3.2),13)
    if n=='grenade': fp=ads=rd.solve_fp(6,-4,12,(0,-25,0))
    if n=='linker': fp=ads=rd.solve_fp(5.5,-4.5,12,(0,-8,0))
    if n=='phone': fp=rd.solve_fp(4.6,-2.6,11,(0,186,0)); ads=rd.solve_fp(0,0,9.2,(0,180,0))
    # third person: hand is at pivot+24, arm hangs with a small forward swing
    tp={'position':[0,24,-1],'rotation':[18,0,0]}
    if n=='phone': tp={'position':[0,24,-2.5],'rotation':[-25,180,0]}
    POSE[n]=(fp,ads); return fp,ads,tp
an={}
for n in geos:
    fp,ads,tp=anims(n)
    for k,p in(('fp',fp),('ads',ads),('tp',tp)): an[f'animation.mcplus.{n}.{k}']={'loop':True,'bones':{'gun':p}}
an['animation.mcplus.minigun.spin']={'loop':True,'bones':{'barrels':{'rotation':[0,0,'q.is_using_item ? q.life_time * 1100 : 0']}}}
w(RP+'/animations/mcplus_held.animation.json',{'format_version':'1.10.0','animations':an})
def attach(ident,n,tex,rcs,close=False):
    first='c.is_first_person'
    animate=([{'ads':first}] if close else [{'fp':first+' && !q.is_sneaking'},{'ads':first+' && q.is_sneaking'}] if n in GUNS else [{'fp':first}])+[{'tp':'!'+first}]
    A={'fp':f'animation.mcplus.{n}.fp','ads':f'animation.mcplus.{n}.ads','tp':f'animation.mcplus.{n}.tp'}
    if n=='minigun': A['spin']='animation.mcplus.minigun.spin'; animate.append('spin')
    w(f'{RP}/attachables/mcplus_{ident}.json',{'format_version':'1.10.0','minecraft:attachable':{'description':{'identifier':'mcplus:'+ident,'materials':{'default':'entity_alphatest','enchanted':'entity_alphatest_glint'},
      'textures':{**tex,'enchanted':'textures/misc/enchanted_item_glint'},'geometry':{'default':f'geometry.mcplus.{n}'},'animations':A,'scripts':{'animate':animate},'render_controllers':rcs}}})
P0={'default':'textures/mcplus/palette'}
for n in geos:
    if n!='phone': attach(n,n,P0,['controller.render.item_default'])
attach('phone','phone',{**P0,'home':'textures/mcplus/phone_home'},['controller.render.mcplus_phone_body','controller.render.mcplus_phone_home'])
for n in range(len(reels)):
    attach(f'phone_reel_{n}','phone',{**P0,**{f'f{i}':f'textures/mcplus/reels/{n}/{i}' for i in range(media.N)}},['controller.render.mcplus_phone_body','controller.render.mcplus_phone_reel'],True)
def rcd(tex,vis,arr=None): 
    d={'geometry':'geometry.default','materials':[{'*':'material.default'}],'textures':[tex],'part_visibility':vis}
    if arr: d['arrays']=arr
    return d
w(RP+'/render_controllers/mcplus.render_controllers.json',{'format_version':'1.10.0','render_controllers':{
 'controller.render.mcplus_entity':{'geometry':'geometry.default','materials':[{'*':'material.default'}],'textures':['texture.default']},
 'controller.render.mcplus_phone_body':rcd('texture.default',[{'*':True},{'screen':False}]),
 'controller.render.mcplus_phone_home':rcd('texture.home',[{'*':False},{'screen':True}]),
 'controller.render.mcplus_phone_reel':rcd(f'array.frames[math.mod(math.floor(q.life_time * {media.FPS}), {media.N})]',[{'*':False},{'screen':True}],{'textures':{'array.frames':[f'texture.f{i}' for i in range(media.N)]}})}})
# ---------- entities
def client(n,geo,anim=None,egg=False,extra=None):
    d={'identifier':'mcplus:'+n,'materials':{'default':'entity_alphatest'},'textures':P0,'geometry':{'default':geo},'render_controllers':['controller.render.mcplus_entity']}
    if anim: d['animations']={'move':anim}; d['scripts']={'animate':['move']}
    w(f'{RP}/entity/mcplus_{n}.entity.json',{'format_version':'1.10.0','minecraft:client_entity':{'description':d}})
wheels=lambda g:{b['name']:{'rotation':['q.modified_distance_moved * 28',0,0]} for b in g['minecraft:geometry'][0]['bones'] if b['name'][0]=='w' and b['name']!='warhead'}
ve={'animation.mcplus.tank':{'loop':True,'bones':{**wheels(vg['tank']),'barrel':{'rotation':["q.property('mcplus:pitch')",0,0]}}},'animation.mcplus.jeep':{'loop':True,'bones':wheels(vg['jeep'])},
 'animation.mcplus.helicopter':{'loop':True,'bones':{'body':{'rotation':['math.min(q.modified_move_speed * 12, 14)',0,0]},'rotor':{'rotation':[0,'q.has_rider ? q.life_time * 1300 : 20',0]},'tail':{'rotation':['q.has_rider ? q.life_time * 1500 : 10',0,0]}}},
 'animation.mcplus.fly':{'loop':True,'bones':{'body':{'rotation':['-q.target_x_rotation','-q.target_y_rotation',0]}}},'animation.mcplus.tumble':{'loop':True,'bones':{'body':{'rotation':['q.life_time * 500','q.life_time * 200',0]}}}}
w(RP+'/animations/mcplus_vehicles.animation.json',{'format_version':'1.10.0','animations':ve})
for n in mo.VEH: client(n,f'geometry.mcplus.{n}',f'animation.mcplus.{n}')
client('rocket','geometry.mcplus.rocket','animation.mcplus.fly'); client('tank_shell','geometry.mcplus.tank_shell','animation.mcplus.fly'); client('grenade','geometry.mcplus.grenade_thrown','animation.mcplus.tumble')
def seat(x,y,z,lo,mx,cam=6): return {'min_rider_count':lo,'max_rider_count':mx,'position':[x,y,z],'third_person_camera_radius':cam,'camera_relax_distance_smoothing':6}
def vehicle(n,hp,wd,ht,seats,fall,extra,props=None):
    c={'minecraft:type_family':{'family':['mcplus_vehicle','inanimate']},'minecraft:collision_box':{'width':wd,'height':ht},'minecraft:health':{'value':hp,'max':hp},'minecraft:nameable':{},'minecraft:persistent':{},'minecraft:is_tamed':{},'minecraft:is_saddled':{},
     'minecraft:breathable':{'total_supply':15,'suffocate_time':0,'breathes_air':True,'breathes_water':True},'minecraft:knockback_resistance':{'value':1},'minecraft:fire_immune':{},'minecraft:conditional_bandwidth_optimization':{},'minecraft:jump.static':{},
     'minecraft:damage_sensor':{'triggers':([{'cause':'fall','deals_damage':'no'}] if fall else [])+[{'cause':'suffocation','deals_damage':'no'}]},'minecraft:behavior.player_ride_tamed':{'priority':0},'minecraft:pushable_by_block':{},
     'minecraft:rideable':{'seat_count':len(seats),'family_types':['player'],'interact_text':'action.mcplus.ride','crouching_skip_interact':True,'pull_in_entities':False,'seats':seats},**extra}
    ds={'identifier':'mcplus:'+n,'is_summonable':True,'is_spawnable':False,'spawn_category':'misc'}
    if props: ds['properties']=props
    w(f'{BP}/entities/{n}.json',{'format_version':'1.26.30','minecraft:entity':{'description':ds,'components':c}})
ground=lambda sp,st:{'minecraft:physics':{},'minecraft:movement':{'value':sp},'minecraft:movement.basic':{},'minecraft:navigation.walk':{},'minecraft:input_ground_controlled':{},'minecraft:variable_max_auto_step':{'base_value':st,'controlled_value':st,'jump_prevented_value':st}}
vehicle('tank',160,3.0,2.2,[seat(0,1.35,.25,0,2,8),seat(-.45,1.35,.9,1,2,8)],True,ground(.17,1.5625),{'mcplus:pitch':{'type':'float','range':[-35.0,18.0],'default':0.0,'client_sync':True}})
vehicle('jeep',60,2.2,1.9,[seat(.38,.55,.15,0,4),seat(-.38,.55,.15,1,4),seat(.38,.55,1.15,2,4),seat(-.38,.55,1.15,3,4)],True,ground(.42,1.0625))
vehicle('helicopter',90,2.4,2.6,[seat(.35,.6,-.8,0,2,9),seat(-.35,.6,-.8,1,2,9)],True,{'minecraft:physics':{'has_gravity':False},'minecraft:can_fly':{},'minecraft:movement':{'value':.05},'minecraft:flying_speed':{'value':.05},'minecraft:movement.hover':{},'minecraft:navigation.float':{'can_path_over_water':True},
  'minecraft:free_camera_controlled':{'strafe_speed_modifier':.6,'backwards_movement_modifier':.5},'minecraft:vertical_movement_action':{'vertical_velocity':.4},'minecraft:body_rotation_always_follows_head':{}})
def projectile(n,g):
    w(f'{BP}/entities/{n}.json',{'format_version':'1.26.30','minecraft:entity':{'description':{'identifier':'mcplus:'+n,'is_summonable':True,'is_spawnable':False,'spawn_category':'misc'},'components':{'minecraft:type_family':{'family':['projectile']},'minecraft:collision_box':{'width':.3,'height':.3},'minecraft:physics':{},
     'minecraft:projectile':{'gravity':g,'power':2.6,'anchor':'eye_height','offset':[0,0,0],'inertia':1,'liquid_inertia':.8,'on_hit':{'stick_in_ground':{'shake_time':0}}} if n!='grenade' else {'gravity':.05,'power':1,'inertia':.98,'should_bounce':True,'on_hit':{}},'minecraft:conditional_bandwidth_optimization':{'default_values':{'max_dropped_ticks':0,'max_optimized_distance':80,'use_motion_prediction_hints':True}}}}})
projectile('rocket',.004); projectile('tank_shell',.02); projectile('grenade',.05)
# ---------- recipes
for res,cnt,pat,key in RECIPES:
    pat=[r.ljust(max(map(len,pat))) for r in pat]
    ks={k:({'tag':v} if v=='minecraft:planks' else {'item':v}) for k,v in key.items()}
    w(f'{BP}/recipes/{res}.json',{'format_version':'1.21.0','minecraft:recipe_shaped':{'description':{'identifier':f'mcplus:{res}_recipe'},'tags':['crafting_table'],'pattern':pat,'key':ks,'unlock':[{'item':next(v for v in key.values() if v!='minecraft:planks')}],'result':{'item':'mcplus:'+res,'count':cnt}}})
for n in mo.VEH: lang[f'entity.mcplus:{n}.name']=NAMES[n+'_item']
w(RP+'/texts/en_US.lang','\n'.join(f'{k}={v}' for k,v in lang.items())+'\n'); w(RP+'/texts/languages.json',['en_US'])
w(BP+'/texts/en_US.lang','pack.name=Minecraft +\n'); w(BP+'/texts/languages.json',['en_US'])
# ---------- scripts
shutil.copytree(HERE+'/src/scripts',BP+'/scripts',ignore=shutil.ignore_patterns('config.js'))
cfg='// generated by build.py\nexport const GUNS = '+json.dumps(GUNS,indent=1)+';\nexport const REELS = '+json.dumps(rc,indent=1,ensure_ascii=False)+';\n'
w(BP+'/scripts/config.js',cfg); w(HERE+'/src/scripts/config.js',cfg)
# ---------- pack icon
bg=Image.new('RGBA',(256,256),(120,180,235,255)); d=ImageDraw.Draw(bg); d.rectangle((0,170,256,256),fill=(95,165,70)); d.rectangle((0,196,256,256),fill=(125,88,58))
t=icon(vg['tank'],tilt(-140,20),220); bg.alpha_composite(t,(18,40)); d.rectangle((196,18,236,30),fill=(255,220,70)); d.rectangle((210,4,222,44),fill=(255,220,70))
img(BP+'/pack_icon.png',bg); img(RP+'/pack_icon.png',bg)
# ---------- zip
dst=HERE+'/Minecraft +.mcaddon'
with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as z:
    for r,_,fs in os.walk(OUT):
        for f in fs: p=os.path.join(r,f); z.write(p,os.path.relpath(p,OUT).replace('\\','/'))
print('OK',dst,round(os.path.getsize(dst)/1e6,1),'MB, version',VER,'reels',len(reels))
if __name__=='__main__' and '--preview' in sys.argv:
    ims=[]; sky=(130,170,220,255)
    for n in geos:
        for a in POSE[n][:2 if n in GUNS or n=='phone' else 1]:
            ims.append(rd.draw(rd.quads(geos[n],{'*':PT,'screen':np.array(reels[len(ims)%5][1][60].convert('RGBA'),float)},{'gun':a},rd.hand_matrix()),rd.fp_view(),320,180,persp=70,bg=sky))
    S=Image.new('RGB',(1280,180*math.ceil(len(ims)/4)+150)); [S.paste(i.convert('RGB'),(k%4*320,k//4*180)) for k,i in enumerate(ims)]
    S.paste((60,60,66),(0,S.height-150,1280,S.height)); [S.paste(i,(k%20*64,S.height-145+k//20*70),i) for k,i in enumerate(icons.values())]
    for k,n in enumerate(('off','linked','on')): S.paste(Image.open(f'{RP}/textures/blocks/mcplus_linker_{n}.png').resize((64,64),0),(k*70,S.height-72))
    S.save(sys.argv[sys.argv.index('--preview')+1]+'/held.png')
    V=Image.new('RGB',(1280,360+320))
    for k,(n,y) in enumerate((('tank',-145),('jeep',-145),('helicopter',-145))): V.paste(rd.draw(rd.quads(vg[n],PT),rd.look(y,22,160,(0,18,0)),426,360,persp=42,bg=sky).convert('RGB'),(k*427,0))
    for r in range(5):
        for j,f in enumerate((8,58)): V.paste(reels[r][1][f].resize((126,224),0),(r*256+j*128,400))
    V.save(sys.argv[sys.argv.index('--preview')+1]+'/veh.png')
