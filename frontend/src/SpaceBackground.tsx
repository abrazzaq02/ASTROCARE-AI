import {useEffect,useRef} from 'react';

export default function SpaceBackground(){
 const mount=useRef<HTMLDivElement>(null);
 useEffect(()=>{
  let active=true;let frame=0;let dispose=()=>{};
  void import('three').then(THREE=>{
   if(!active||!mount.current)return;
   const host=mount.current;
   try{
    const scene=new THREE.Scene();
    const camera=new THREE.PerspectiveCamera(58,window.innerWidth/window.innerHeight,.1,120);
    camera.position.z=0;
    const renderer=new THREE.WebGLRenderer({alpha:true,antialias:false,powerPreference:'low-power'});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.25));
    renderer.setSize(window.innerWidth,window.innerHeight);
    host.appendChild(renderer.domElement);

    const starCount=560;
    const positions=new Float32Array(starCount*3);
    const speeds=new Float32Array(starCount);
    for(let i=0;i<starCount;i++){
     positions[i*3]=(Math.random()-.5)*58;
     positions[i*3+1]=(Math.random()-.5)*36;
     positions[i*3+2]=-Math.random()*78-2;
     speeds[i]=.18+Math.random()*.6;
    }
    const starGeometry=new THREE.BufferGeometry();
    starGeometry.setAttribute('position',new THREE.BufferAttribute(positions,3));
    const stars=new THREE.Points(starGeometry,new THREE.PointsMaterial({color:0xa9d9ff,size:.16,transparent:true,opacity:.72,sizeAttenuation:true,depthWrite:false}));
    scene.add(stars);

    const planetGroup=new THREE.Group();
    planetGroup.position.set(11,2,-34);
    scene.add(planetGroup);
    planetGroup.add(new THREE.Mesh(
     new THREE.SphereGeometry(4.3,40,28),
     new THREE.MeshStandardMaterial({color:0x0b3d76,emissive:0x061a38,roughness:.95,metalness:.05})
    ));
    planetGroup.add(new THREE.Mesh(
     new THREE.SphereGeometry(4.48,32,24),
     new THREE.MeshBasicMaterial({color:0x36aaff,transparent:true,opacity:.12,side:THREE.BackSide,blending:THREE.AdditiveBlending,depthWrite:false})
    ));
    planetGroup.add(new THREE.Mesh(
     new THREE.SphereGeometry(4.31,24,16),
     new THREE.MeshBasicMaterial({color:0x5abaff,wireframe:true,transparent:true,opacity:.08,depthWrite:false})
    ));
    const ring=new THREE.Mesh(
     new THREE.TorusGeometry(6.1,.035,5,112),
     new THREE.MeshBasicMaterial({color:0x4ab9ff,transparent:true,opacity:.28})
    );
    ring.rotation.set(1.18,.18,-.2);
    planetGroup.add(ring);
    scene.add(new THREE.AmbientLight(0x9bcfff,.65));
    const sunlight=new THREE.DirectionalLight(0x80caff,2.1);
    sunlight.position.set(-12,10,8);
    scene.add(sunlight);

    const reducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const clock=new THREE.Clock();
    const render=()=>{
     const delta=Math.min(clock.getDelta(),.05);
     if(!reducedMotion){
      for(let i=0;i<starCount;i++){
       const z=i*3+2;
       positions[z]+=speeds[i]*delta;
       if(positions[z]>1){
        positions[i*3]=(Math.random()-.5)*58;
        positions[i*3+1]=(Math.random()-.5)*36;
        positions[z]=-80;
       }
      }
      starGeometry.attributes.position.needsUpdate=true;
      planetGroup.rotation.y+=delta*.025;
      ring.rotation.z-=delta*.012;
     }
     renderer.render(scene,camera);
     if(!reducedMotion)frame=requestAnimationFrame(render);
    };
    const resize=()=>{
     camera.aspect=window.innerWidth/window.innerHeight;
     camera.updateProjectionMatrix();
     renderer.setSize(window.innerWidth,window.innerHeight);
     renderer.render(scene,camera);
    };
    window.addEventListener('resize',resize);
    render();
    dispose=()=>{
     cancelAnimationFrame(frame);
     window.removeEventListener('resize',resize);
     scene.traverse(object=>{
      if(object instanceof THREE.Mesh||object instanceof THREE.Points){
       object.geometry.dispose();
       const materials=Array.isArray(object.material)?object.material:[object.material];
       materials.forEach(material=>material.dispose());
      }
     });
     renderer.dispose();
     renderer.domElement.remove();
    };
   }catch(error){
    console.error('Space background could not be initialized.',error);
   }
  }).catch(error=>console.error('Space background could not be loaded.',error));
  return()=>{active=false;dispose()};
 },[]);
 return <div ref={mount} className="space-background" aria-hidden="true"/>;
}
