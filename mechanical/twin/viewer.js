import * as T from "three"
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js"
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js"

const el = id => document.getElementById(id)
async function show() {
  const bytes = Uint8Array.from(atob(window.twin), c => c.charCodeAt(0))
  const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, "")
  const model = []
  scene.traverse(o => {
    if (!o.isMesh) return
    o.geometry.computeVertexNormals()
    o.material.side = T.DoubleSide
    model.push(o)
  })
  const canvas = el("model")
  const renderer = new T.WebGLRenderer({ canvas, alpha:true, antialias:true })
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  const cam = new T.PerspectiveCamera(33, 1, .0003, 4)
  const orbit = new OrbitControls(cam, canvas)
  orbit.minDistance=.012
  orbit.maxDistance=1.4
  const draw = () => renderer.render(scene, cam)
  scene.add(new T.HemisphereLight(0xffffff,0xe0ecff,1.8))
  for (const [x,y,z,p] of [[-1,2,1,2],[1,1,-1,1.25],[1,-1,1,.6]]) {
    const light = new T.DirectionalLight(0xfffbf3,p)
    light.position.set(x,y,z)
    scene.add(light)
  }
  const modes = [
    ["Station", [0,46,0], [-.7,.66,1], 119, "Original winding, P1 and supports with the twin electronics."],
    ["Stack", [0,132,13], [-.56,1,.82], 64, "RB02 in blue and RB03 in red share the four existing posts."],
    ["Exploded", [0,147,13], [-.48,.67,1], 81, "Cards lifted 34 mm for inspection. Pins mount below each card."],
    ["Carrier", [0,123,13], [0,1,.001], 56, "RB01 · 100 × 80 mm · Optional trim, seed and injection parts omitted."],
    ["Feedback", [-27.5,137,13], [-.18,1,.32], 47, "RB02 · R10 intentionally open. The trimmers set the two weights."],
    ["Inhibit", [27.5,137,13], [.18,1,.32], 47, "RB03 · Supply, permit and seed headers along the outer edge."],
    ["Straps", [0,120,16], [0,-1,.24], 61, "Underside · Terminal hardware and both straps. Verify insulation and bends on actual parts."]
  ]
  let index = 0
  function select(i) {
    index=i
    const [,aim,dir,size,caption]=modes[i]
    for (const o of model) {
      const k=o.name
      o.visible= i===0 || (i===1||i===2 ? /^(RB|Screw|Head|Spacer|stack)/.test(k) :
        i===6 ? /^(RB01|rxhot|rxreturn|stack)/.test(k.replaceAll(".","")) : k.startsWith("RB0"+(i-2)))
      o.position.y=i===2 ? (/^RB0[23]/.test(k) ? .034 : /^(Screw|Head)/.test(k) ? .064 : /^Spacer/.test(k) ? .013 : 0) : 0
    }
    orbit.target.set(...aim).multiplyScalar(.001)
    cam.position.copy(orbit.target).add(new T.Vector3(...dir).normalize().multiplyScalar(size*.001/Math.sin(Math.atan(Math.tan(cam.fov*Math.PI/360)*Math.min(cam.aspect,1)))))
    orbit.update()
    el("caption").textContent=caption
    Array.from(el("tabs").children).forEach((btn,j)=>btn.setAttribute("aria-pressed",j===i))
    draw()
  }
  modes.forEach(([name],i)=>{
    const btn=document.createElement("button")
    btn.textContent=name
    btn.onclick=()=>select(i)
    el("tabs").append(btn)
  })
  function resize() {
    const {clientWidth:w, clientHeight:h}=el("view")
    renderer.setSize(w,h,false)
    cam.aspect=w/h
    cam.updateProjectionMatrix()
    select(index)
  }
  orbit.addEventListener("change",draw)
  new ResizeObserver(resize).observe(el("view"))
  resize()
}
show().catch(e=>{
  el("caption").textContent="WebGL could not start. Open Twin.glb or Stack.step in a 3D viewer."
  console.error(e)
})
