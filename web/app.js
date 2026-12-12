(function () {
  "use strict";

  var canvas = document.getElementById("stage");
  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  if (THREE.SRGBColorSpace !== undefined) {
    renderer.outputColorSpace = THREE.SRGBColorSpace;
  } else if (THREE.sRGBEncoding !== undefined) {
    renderer.outputEncoding = THREE.sRGBEncoding;
  }

  function makeEnv() {
    var c = document.createElement("canvas");
    c.width = 64; c.height = 32;
    var ctx = c.getContext("2d");
    var g = ctx.createLinearGradient(0, 0, 0, 32);
    g.addColorStop(0, "#46535f");
    g.addColorStop(0.55, "#232930");
    g.addColorStop(1, "#14171b");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 64, 32);
    ctx.fillStyle = "rgba(255,244,224,0.55)";
    ctx.fillRect(8, 3, 20, 5);
    ctx.fillStyle = "rgba(160,200,235,0.3)";
    ctx.fillRect(38, 6, 16, 4);
    var tex = new THREE.CanvasTexture(c);
    tex.mapping = THREE.EquirectangularReflectionMapping;
    var pmrem = new THREE.PMREMGenerator(renderer);
    var env = pmrem.fromEquirectangular(tex).texture;
    pmrem.dispose();
    tex.dispose();
    return env;
  }

  var scene = new THREE.Scene();
  scene.background = new THREE.Color(0x171b21);
  scene.fog = new THREE.Fog(0x171b21, 26, 56);
  scene.environment = makeEnv();

  var camera = new THREE.PerspectiveCamera(42, 1, 0.1, 120);
  var camTarget = new THREE.Vector3(0, 1.2, -1.0);
  var camDist = 13.0;
  var camYaw = 0.36;
  var camPitch = 0.26;

  var PRESETS = {
    "全景": { t: [0, 1.2, -1.0], d: 13.0, yaw: 0.36, pitch: 0.26 },
    "通风橱": { t: [-3.2, 1.4, -4.02], d: 5.0, yaw: 0.20, pitch: 0.14 },
    "试剂柜": { t: [-0.7, 1.1, -4.26], d: 4.0, yaw: 0.26, pitch: 0.12 },
    "门": { t: [-6.0, 1.3, 2.3], d: 5.0, yaw: 1.30, pitch: 0.10 }
  };

  function placeCamera() {
    var cp = Math.cos(camPitch);
    camera.position.set(
      camTarget.x + camDist * cp * Math.sin(camYaw),
      camTarget.y + camDist * Math.sin(camPitch),
      camTarget.z + camDist * cp * Math.cos(camYaw)
    );
    camera.lookAt(camTarget);
  }

  scene.add(new THREE.HemisphereLight(0xb8cfe4, 0x24282e, 0.72));
  var key = new THREE.DirectionalLight(0xfff0d8, 1.55);
  key.position.set(-14, 11, 3);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = -14;
  key.shadow.camera.right = 14;
  key.shadow.camera.top = 14;
  key.shadow.camera.bottom = -14;
  key.shadow.bias = -0.0012;
  key.shadow.normalBias = 0.02;
  scene.add(key);

  var fill = new THREE.DirectionalLight(0x8fb6d8, 0.55);
  fill.position.set(-9, 6, -7);
  scene.add(fill);

  var rim = new THREE.DirectionalLight(0xc9d8e4, 0.35);
  rim.position.set(2, 4, -11);
  scene.add(rim);

  var meshes = {};
  var pickedId = null;
  var pickedMesh = null;
  var state = { values: {}, people_present: [], stock: {} };
  var currentRole = null;
  var anims = [];
  var relockTimer = null;
  var busy = false;

  var bottleColors = ["#9fc4dd", "#e0c574", "#8fd0a8", "#e0938f", "#b39fd8"];

  function roundedBox(w, h, d, color, radius) {
    var r = Math.min(radius === undefined ? 0.045 : radius,
      Math.min(w, h, d) * 0.4);
    var shape = new THREE.Shape();
    var x = -w / 2, y = -h / 2;
    shape.moveTo(x + r, y);
    shape.lineTo(x + w - r, y);
    shape.quadraticCurveTo(x + w, y, x + w, y + r);
    shape.lineTo(x + w, y + h - r);
    shape.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    shape.lineTo(x + r, y + h);
    shape.quadraticCurveTo(x, y + h, x, y + h - r);
    shape.lineTo(x, y + r);
    shape.quadraticCurveTo(x, y, x + r, y);
    var geo = new THREE.ExtrudeGeometry(shape, {
      depth: d - r * 2, bevelEnabled: true,
      bevelSize: r, bevelThickness: r, bevelSegments: 2, curveSegments: 4
    });
    geo.translate(0, 0, -d / 2 + r);
    return new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
      color: new THREE.Color(color), roughness: 0.62, metalness: 0.08
    }));
  }

  function bottleMesh(color) {
    var pts = [];
    pts.push(new THREE.Vector2(0.0, 0.0));
    pts.push(new THREE.Vector2(0.085, 0.0));
    pts.push(new THREE.Vector2(0.085, 0.19));
    pts.push(new THREE.Vector2(0.062, 0.235));
    pts.push(new THREE.Vector2(0.036, 0.27));
    pts.push(new THREE.Vector2(0.036, 0.32));
    pts.push(new THREE.Vector2(0.044, 0.335));
    pts.push(new THREE.Vector2(0.044, 0.352));
    pts.push(new THREE.Vector2(0.0, 0.352));
    var geo = new THREE.LatheGeometry(pts, 18);
    geo.translate(0, -0.176, 0);
    return new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(color), roughness: 0.1, metalness: 0.05,
      clearcoat: 0.85, clearcoatRoughness: 0.12,
      transparent: true, opacity: 0.88
    }));
  }

  function buildRoom(room) {
    var fw = room.floor[0], fd = room.floor[1], h = room.wall_height;
    var t = room.wall_thickness || 0.12;
    var floor = new THREE.Mesh(
      new THREE.PlaneGeometry(fw, fd),
      new THREE.MeshStandardMaterial({ color: 0x2b3038, roughness: 0.82,
        metalness: 0.06 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    var nx = Math.round(fw * 2), nz = Math.round(fd * 2);
    var pts = [];
    var i;
    for (i = 0; i <= nx; i++) {
      var gx = -fw / 2 + i * fw / nx;
      pts.push(gx, 0, -fd / 2, gx, 0, fd / 2);
    }
    for (i = 0; i <= nz; i++) {
      var gz = -fd / 2 + i * fd / nz;
      pts.push(-fw / 2, 0, gz, fw / 2, 0, gz);
    }
    var gridGeo = new THREE.BufferGeometry();
    gridGeo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    var grid = new THREE.LineSegments(gridGeo, new THREE.LineBasicMaterial({
      color: 0x39404a, transparent: true, opacity: 0.55
    }));
    grid.position.y = 0.012;
    scene.add(grid);

    var wallMat = new THREE.MeshStandardMaterial({
      color: 0x3a4149, roughness: 0.9, side: THREE.DoubleSide
    });
    var shellMat = new THREE.MeshStandardMaterial({
      color: 0x333a42, roughness: 0.92, side: THREE.FrontSide
    });

    var back = new THREE.Mesh(new THREE.BoxGeometry(fw, h, t), wallMat);
    back.position.set(0, h / 2, -fd / 2 - t / 2);
    back.receiveShadow = true;
    scene.add(back);

    var shape = new THREE.Shape();
    shape.moveTo(-fd / 2, 0);
    shape.lineTo(fd / 2, 0);
    shape.lineTo(fd / 2, h);
    shape.lineTo(-fd / 2, h);
    shape.lineTo(-fd / 2, 0);
    [[-3.15, -1.45, 0, 2.45], [0.35, 2.85, 0.95, 2.45]].forEach(function (r) {
      var hole = new THREE.Path();
      hole.moveTo(r[0], r[2]);
      hole.lineTo(r[1], r[2]);
      hole.lineTo(r[1], r[3]);
      hole.lineTo(r[0], r[3]);
      hole.lineTo(r[0], r[2]);
      shape.holes.push(hole);
    });
    var left = new THREE.Mesh(
      new THREE.ExtrudeGeometry(shape, { depth: t, bevelEnabled: false }),
      wallMat
    );
    left.rotation.y = Math.PI / 2;
    left.position.set(-fw / 2 - t, 0, 0);
    left.receiveShadow = true;
    scene.add(left);

    var front = new THREE.Mesh(new THREE.PlaneGeometry(fw, h), shellMat);
    front.position.set(0, h / 2, fd / 2);
    front.rotation.y = Math.PI;
    scene.add(front);

    var right = new THREE.Mesh(new THREE.PlaneGeometry(fd, h), shellMat);
    right.position.set(fw / 2, h / 2, 0);
    right.rotation.y = -Math.PI / 2;
    scene.add(right);

    var ceiling = new THREE.Mesh(new THREE.PlaneGeometry(fw, fd), shellMat);
    ceiling.position.set(0, h, 0);
    ceiling.rotation.x = Math.PI / 2;
    scene.add(ceiling);

    var skirtMat = new THREE.MeshStandardMaterial({
      color: 0x4a525c, roughness: 0.7
    });
    [[0, -fd / 2 + 0.03, fw, 0.06], [0, fd / 2 - 0.03, fw, 0.06],
      [-fw / 2 + 0.03, 0, 0.06, fd], [fw / 2 - 0.03, 0, 0.06, fd]
    ].forEach(function (s) {
      var sk = new THREE.Mesh(new THREE.BoxGeometry(s[2], 0.14, s[3]), skirtMat);
      sk.position.set(s[0], 0.07, s[1]);
      scene.add(sk);
    });
  }

  function buildObject(def) {
    var g = new THREE.Group();
    var w = def.size[0], hh = def.size[1], d = def.size[2];
    var body;
    if (def.id === "fume_hood") {
      body = roundedBox(w, 1.7, 0.06, def.color, 0.02);
      body.position.set(0, 1.75, -d / 2 + 0.03);
    } else {
      body = roundedBox(w, hh, d, def.color);
      body.position.y = hh / 2;
    }
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);

    var hinge = null;
    var doorL = null, doorR = null;

    if (def.id === "fume_hood") {
      var plinth = roundedBox(w - 0.06, 0.85, d - 0.06, "#5d6874", 0.02);
      plinth.position.y = 0.425;
      plinth.castShadow = true;
      g.add(plinth);

      var worktop = roundedBox(w + 0.06, 0.05, d + 0.06, "#8f97a3", 0.015);
      worktop.position.y = 0.875;
      worktop.castShadow = true;
      g.add(worktop);

      var sideL = roundedBox(0.06, 1.7, d, def.color, 0.02);
      sideL.position.set(-w / 2 + 0.03, 1.75, 0);
      g.add(sideL);
      var sideR = sideL.clone();
      sideR.position.x = w / 2 - 0.03;
      g.add(sideR);

      var hoodTop = roundedBox(w, 0.08, d, def.color, 0.02);
      hoodTop.position.y = 2.56;
      g.add(hoodTop);

      var inner = roundedBox(w - 0.14, 1.58, 0.03, "#242a31", 0.01);
      inner.position.set(0, 1.72, -d / 2 + 0.075);
      inner.name = "glow";
      g.add(inner);

      var panel = roundedBox(w - 0.4, 0.7, 0.04, "#a9c6da", 0.01);
      panel.material.transparent = true;
      panel.material.opacity = 0.22;
      panel.material.roughness = 0.08;
      panel.position.set(0, 2.15, d / 2 - 0.04);
      g.add(panel);

      var sash = roundedBox(w - 0.4, 0.9, 0.05, "#bcd2e2", 0.02);
      sash.material.transparent = true;
      sash.material.opacity = 0.26;
      sash.material.roughness = 0.08;
      sash.material.metalness = 0.15;
      sash.position.set(0, 1.35, d / 2 + 0.02);
      sash.name = "sash";
      g.add(sash);

      var lamp = new THREE.PointLight(0x9fd8ff, 0.0, 4.5);
      lamp.position.set(0, 2.45, 0.15);
      lamp.name = "lamp";
      g.add(lamp);
    }

    if (def.kind === "consumable_store") {
      body.material.color.set("#6b5747");
      body.material.transparent = true;
      body.material.opacity = 0.2;

      [0.06, 0.72, 1.36, 1.94].forEach(function (sy) {
        var shelf = roundedBox(w - 0.1, 0.04, d - 0.05, "#4b3d31", 0.012);
        shelf.position.y = sy;
        shelf.castShadow = true;
        g.add(shelf);
      });

      [[-w / 2, 0.39, "doorL"], [w / 2, -0.39, "doorR"]].forEach(function (s) {
        var pivot = new THREE.Group();
        pivot.position.set(s[0], 0, d / 2 + 0.03);
        pivot.name = s[2];
        var leaf = roundedBox(w / 2 - 0.02, 1.88, 0.06, def.color, 0.02);
        leaf.position.set(s[1], 1.0, 0);
        leaf.castShadow = true;
        pivot.add(leaf);
        g.add(pivot);
        if (s[2] === "doorL") doorL = pivot; else doorR = pivot;
      });

      var holder = new THREE.Group();
      holder.name = "bottles";
      g.add(holder);
    }

    if (def.id === "door") {
      var jamb = roundedBox(w + 0.22, hh + 0.12, 0.1, "#6c737c", 0.02);
      jamb.position.set(0, (hh + 0.12) / 2, 0.03);
      g.add(jamb);

      hinge = new THREE.Group();
      hinge.position.set(w / 2, 0, 0);
      hinge.name = "hinge";
      g.add(hinge);

      g.remove(body);
      body.geometry.dispose();
      body = roundedBox(w - 0.04, hh - 0.04, d, def.color, 0.02);
      body.geometry.translate(-(w - 0.04) / 2, 0, 0);
      body.position.y = (hh - 0.04) / 2 + 0.02;
      body.castShadow = true;
      hinge.add(body);
    }

    if (def.id === "autoclave") {
      var lid = new THREE.Mesh(
        new THREE.CylinderGeometry(0.28, 0.3, 0.1, 20),
        new THREE.MeshStandardMaterial({ color: 0xb6bec8, roughness: 0.4,
          metalness: 0.35 })
      );
      lid.position.y = hh + 0.05;
      lid.castShadow = true;
      g.add(lid);
    }

    if (def.id === "centrifuge") {
      var cap = new THREE.Mesh(
        new THREE.CylinderGeometry(0.2, 0.2, 0.05, 18),
        new THREE.MeshStandardMaterial({ color: 0x4d5761, roughness: 0.5,
          metalness: 0.2 })
      );
      cap.position.y = hh + 0.025;
      cap.castShadow = true;
      g.add(cap);
    }

    if (def.id.indexOf("ceiling_light") === 0) {
      var tube = new THREE.PointLight(0xdce8f4, 1.5, 9.5, 1.6);
      tube.position.set(0, -0.2, 0);
      g.add(tube);
      body.material.emissive.set(0x9fb4c8);
    }

    var lever = null;
    if (def.state_key) {
      var px = w / 2 + 0.04, py = hh * 0.62, pz = def.lever_z || 0;
      var plate = roundedBox(0.05, 0.26, 0.2, "#3c434b", 0.015);
      plate.position.set(px, py, pz);
      g.add(plate);
      lever = roundedBox(0.16, 0.045, 0.045, "#e0a63c", 0.02);
      lever.geometry.translate(0.08, 0, 0);
      lever.position.set(px, py, pz);
      lever.name = "lever";
      lever.castShadow = true;
      g.add(lever);
    }

    g.position.set(def.pos[0], def.pos[1], def.pos[2]);
    if (def.rot) g.rotation.y = def.rot;
    g.userData = { id: def.id, def: def, body: body, lever: lever,
      hinge: hinge, doorL: doorL, doorR: doorR };
    scene.add(g);
    meshes[def.id] = g;
    if (def.kind === "consumable_store") fillBottles(g);
  }

  function fillBottles(g) {
    var holder = g.getObjectByName("bottles");
    if (!holder) return;
    while (holder.children.length) holder.remove(holder.children[0]);
    var ids = Object.keys(state.stock || {}).sort();
    var ys = [0.256, 0.916, 1.556];
    ids.forEach(function (id, col) {
      var count = state.stock[id] | 0;
      for (var i = 0; i < count; i++) {
        var b = bottleMesh(bottleColors[col % bottleColors.length]);
        b.position.set(-0.54 + col * 0.36, ys[Math.floor(i / 2)],
          (i % 2) ? 0.09 : -0.09);
        b.castShadow = true;
        b.userData.pickId = id;
        b.userData.pickLabel = "瓶 " + id;
        holder.add(b);
      }
    });
    if (pickedId) {
      pickedMesh = holder.children.filter(function (c) {
        return c.userData.pickId === pickedId;
      })[0] || null;
    }
    holder.updateMatrixWorld(true);
  }

  function tween(obj, prop, from, to, ms) {
    anims = anims.filter(function (a) {
      return !(a.obj === obj && a.prop === prop);
    });
    anims.push({ obj: obj, prop: prop, from: from, to: to,
      t0: performance.now(), ms: ms });
  }

  function stepAnims() {
    var now = performance.now();
    anims = anims.filter(function (a) {
      var k = Math.min(1, (now - a.t0) / a.ms);
      var e = 1 - Math.pow(1 - k, 3);
      a.obj[a.prop] = a.from + (a.to - a.from) * e;
      return k < 1;
    });
  }

  function applyLook(id) {
    var g = meshes[id];
    if (!g) return;
    var body = g.userData.body;
    var def = g.userData.def;
    var lit = (id.indexOf("ceiling_light") === 0) ? 0x9fb4c8 : 0x000000;
    body.material.emissive.set(id === pickedId ? 0x27527a : lit);

    var key = def.state_key;
    var val = key ? state.values[key] : null;

    if (id === "fume_hood") {
      var up = (val === "on");
      var sash = g.getObjectByName("sash");
      if (sash) tween(sash.position, "y", sash.position.y,
        up ? 2.05 : 1.35, 320);
      var glow = g.getObjectByName("glow");
      if (glow) {
        glow.material.color.set(up ? 0x3a5666 : 0x242a31);
        glow.material.emissive.set(up ? 0x2e6a8f : 0x000000);
      }
      var lamp = g.getObjectByName("lamp");
      if (lamp) tween(lamp, "intensity", lamp.intensity, up ? 2.6 : 0, 320);
    }

    if (def.kind === "consumable_store") {
      var open = (val === "open");
      var dl = g.userData.doorL, dr = g.userData.doorR;
      if (dl) tween(dl.rotation, "y", dl.rotation.y, open ? -1.75 : 0, 420);
      if (dr) tween(dr.rotation, "y", dr.rotation.y, open ? 1.75 : 0, 420);
      body.material.emissive.set(open ? 0x2f4a38 :
        (id === pickedId ? 0x27527a : 0x000000));
      fillBottles(g);
    }

    if (g.userData.hinge) {
      tween(g.userData.hinge.rotation, "y", g.userData.hinge.rotation.y,
        val === "open" ? 1.5 : 0, 420);
      body.material.color.set(val === "open" ? 0x6c8f6c : def.color);
    }

    if (def.kind === "device" && id !== "fume_hood" && val === "running") {
      body.material.emissive.set(id === pickedId ? 0x27527a : 0x2f5a4a);
    }

    if (g.userData.lever) {
      var on = (val === "on") || (val === "open") || (val === "unlocked") ||
        (val === "running");
      tween(g.userData.lever.rotation, "z", g.userData.lever.rotation.z,
        on ? -0.5 : 0.5, 260);
      g.userData.lever.material.color.set(on ? 0x4caf7d : 0xe0a63c);
    }
  }

  var people = [];

  function personMesh(color) {
    var p = new THREE.Group();
    var mat = new THREE.MeshStandardMaterial({ color: color, roughness: 0.7 });
    var legs = new THREE.Mesh(
      new THREE.CylinderGeometry(0.13, 0.15, 0.85, 12), mat);
    legs.position.y = 0.425;
    var torso = new THREE.Mesh(
      new THREE.CylinderGeometry(0.19, 0.16, 0.62, 14), mat);
    torso.position.y = 1.16;
    var head = new THREE.Mesh(new THREE.SphereGeometry(0.115, 16, 12),
      new THREE.MeshStandardMaterial({ color: 0xd8b49a, roughness: 0.6 }));
    head.position.y = 1.585;
    [legs, torso, head].forEach(function (m) { m.castShadow = true; p.add(m); });
    return p;
  }

  function buildPeople() {
    [[-1.2, 2.0], [0.6, 2.4]].forEach(function (s, i) {
      var p = personMesh([0x4a7fb5, 0xb5764a][i]);
      p.position.set(s[0], 0, s[1]);
      p.visible = false;
      scene.add(p);
      people.push(p);
    });
  }

  function applyPeople() {
    var n = (state.people_present || []).length;
    people.forEach(function (p, i) { p.visible = i < n; });
  }

  function refreshLooks() {
    applyPeople();
    Object.keys(meshes).forEach(applyLook);
    scene.traverse(function (o) {
      if (!o.userData || !o.userData.pickId) return;
      o.material.emissive.set(o === pickedMesh ? 0x2c5f8f : 0x000000);
    });
  }

  var raycaster = new THREE.Raycaster();
  var mouse = new THREE.Vector2();
  var dragging = false;
  var dragMoved = false;
  var lastX = 0, lastY = 0;

  canvas.addEventListener("pointerdown", function (e) {
    dragging = true; dragMoved = false;
    lastX = e.clientX; lastY = e.clientY;
  });

  canvas.addEventListener("pointermove", function (e) {
    if (!dragging) return;
    var dx = e.clientX - lastX, dy = e.clientY - lastY;
    if (Math.abs(dx) + Math.abs(dy) > 3) dragMoved = true;
    camYaw -= dx * 0.006;
    camPitch = Math.max(0.1, Math.min(1.15, camPitch + dy * 0.005));
    lastX = e.clientX; lastY = e.clientY;
    placeCamera();
  });

  window.addEventListener("pointerup", function () { dragging = false; });

  canvas.addEventListener("click", function (e) {
    if (dragMoved) return;
    var r = canvas.getBoundingClientRect();
    mouse.x = ((e.clientX - r.left) / r.width) * 2 - 1;
    mouse.y = -((e.clientY - r.top) / r.height) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);

    var hits = raycaster.intersectObjects(scene.children, true);
    var lever = null, bottle = null, owner = null;
    for (var i = 0; i < hits.length; i++) {
      var o = hits[i].object;
      if (!lever && o.name === "lever") lever = o;
      if (!bottle && o.userData && o.userData.pickId) bottle = o;
      if (!owner) {
        var p = o;
        while (p && !p.userData.id) p = p.parent;
        if (p && p.userData.id) owner = p;
      }
    }

    if (lever) {
      var lo = lever.parent;
      if (lo && lo.userData.def && lo.userData.def.state_key) {
        toggleState(lo.userData.def.state_key);
        return;
      }
    }
    if (bottle) {
      pickedId = bottle.userData.pickId;
      pickedMesh = bottle;
      refreshLooks();
      document.getElementById("picked").textContent =
        "已选中：" + bottle.userData.pickLabel + "（" + pickedId + "）";
      return;
    }
    if (!owner) return;
    if (owner.userData.id === "cabinet") {
      pickedId = null; pickedMesh = null;
      refreshLooks();
      document.getElementById("picked").textContent =
        "试剂柜：点柜里的瓶子，选要取的东西";
      return;
    }
    if (owner.userData.def.clickable) {
      pickedId = owner.userData.id;
      pickedMesh = owner.userData.body;
      refreshLooks();
      document.getElementById("picked").textContent =
        "已选中：" + owner.userData.def.label + "（" + owner.userData.id + "）";
    }
  });

  canvas.addEventListener("wheel", function (e) {
    camDist = Math.max(5, Math.min(28, camDist + e.deltaY * 0.012));
    placeCamera();
  });

  function toggleState(key) {
    var cur = state.values[key];
    var flip = (cur === "on" || cur === "open" || cur === "unlocked" ||
      cur === "running");
    if (key.endsWith(".on")) state.values[key] = flip ? "off" : "on";
    else if (key.endsWith(".lock")) state.values[key] = flip ? "locked" : "unlocked";
    else if (key.endsWith(".state")) state.values[key] = flip ? "idle" : "running";
    else state.values[key] = flip ? "closed" : "open";
    pushState({ values: oneValue(key) });
  }

  function oneValue(key) {
    var v = {};
    v[key] = state.values[key];
    return v;
  }

  function pushState(patch) {
    busy = true;
    fetch("/api/state", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch || {})
    })
      .then(function (r) { return r.json(); })
      .then(function (msg) {
        busy = false;
        if (msg.error) return;
        setConn(true);
        state.values = msg.values;
        state.stock = msg.stock;
        state.people_present = msg.people_present || [];
        renderState();
        renderLog();
        refreshLooks();
      })
      .catch(function () { busy = false; setConn(false); });
  }

  function pullState() {
    if (busy) return;
    busy = true;
    fetch("/api/state")
      .then(function (r) { return r.json(); })
      .then(function (msg) {
        busy = false;
        if (msg.error) return;
        setConn(true);
        var changed = JSON.stringify(msg.values) !== JSON.stringify(state.values) ||
          JSON.stringify(msg.stock) !== JSON.stringify(state.stock) ||
          JSON.stringify(msg.people_present || []) !== JSON.stringify(state.people_present);
        state.values = msg.values;
        state.stock = msg.stock;
        state.people_present = msg.people_present || [];
        renderState();
        if (changed) {
          refreshLooks();
          renderLog();
        }
      })
      .catch(function () { busy = false; setConn(false); });
  }

  function setConn(ok) {
    document.getElementById("conn").textContent = ok ? "已连接" : "连接中断";
  }

  function renderState() {
    var t = document.getElementById("state");
    var rows = [];
    Object.keys(state.values).forEach(function (k) {
      rows.push("<tr><td>" + k + "</td><td>" + state.values[k] + "</td></tr>");
    });
    Object.keys(state.stock).forEach(function (k) {
      rows.push("<tr><td>余量 " + k + "</td><td>" + state.stock[k] + "</td></tr>");
    });
    var who = state.people_present || [];
    rows.push("<tr><td>在场</td><td>" +
      (who.length ? who.join(" ") : "空") +
      "</td></tr>");
    t.innerHTML = rows.join("");
  }

  function renderLog() {
    fetch("/api/log").then(function (r) { return r.json(); })
      .then(function (d) {
        var ol = document.getElementById("log");
        ol.innerHTML = (d.messages || []).slice(-24).reverse().map(function (m) {
          var arrow = m.dir === "in" ? "→ 终端" : "← 终端";
          return "<li><b>" + m.type + "</b> " + arrow + " " + m.ts + "</li>";
        }).join("");
      });
  }

  function loadScene() {
    return fetch("/api/scene").then(function (r) { return r.json(); })
      .then(function (data) {
        var layout = data.view || { objects: [] };
        buildRoom(layout.room || { floor: [12, 9], wall_height: 3.2 });
        (layout.objects || []).forEach(buildObject);
        buildPeople();

        state = data.state;
        renderState();
        refreshLooks();

        var sel = document.getElementById("role");
        sel.innerHTML = "<option value=\"\">选一个角色</option>" +
          (data.people || []).map(function (p) {
            return "<option value=\"" + p.card + "\">" + p.name +
              " · " + p.role + "</option>";
          }).join("");
        sel.addEventListener("change", function () {
          var prev = currentRole;
          currentRole = sel.value;
          var patch = {};
          if (prev) patch.people_remove = [prev];
          if (!currentRole) {
            document.getElementById("who").textContent = "还没选人";
          } else {
            var me = (data.people || []).filter(function (p) {
              return p.card === currentRole;
            })[0];
            patch.people_add = [currentRole];
            document.getElementById("who").textContent = "已刷卡：" +
              (me ? me.name : currentRole) + "（" + currentRole + "）";
          }
          pushState(patch);
        });

        var cam = document.getElementById("cams");
        cam.innerHTML = Object.keys(PRESETS).map(function (k) {
          return "<button type=\"button\" data-cam=\"" + k + "\">" + k + "</button>";
        }).join(" ");
        cam.addEventListener("click", function (e) {
          var k = e.target.getAttribute && e.target.getAttribute("data-cam");
          if (!k || !PRESETS[k]) return;
          var p = PRESETS[k];
          camTarget.set(p.t[0], p.t[1], p.t[2]);
          camDist = p.d;
          camYaw = p.yaw;
          camPitch = p.pitch;
          placeCamera();
        });

        renderLog();
      });
  }

  document.getElementById("say").addEventListener("submit", function (e) {
    e.preventDefault();
    var text = document.getElementById("text").value.trim();
    var v = document.getElementById("verdict");
    if (!currentRole) {
      v.className = "verdict CLARIFY";
      v.textContent = "先选角色，身份只来自刷卡。";
      return;
    }
    if (!pickedId) {
      v.className = "verdict CLARIFY";
      v.textContent = "先在场景里点一样东西，对象由点的决定。";
      return;
    }
    if (!text) return;

    fetch("/api/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        identity: { card: currentRole },
        target: { id: pickedId },
        utterance: text
      })
    })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        var d = res.decision;
        v.className = "verdict " + d.verdict;
        v.textContent = d.verdict + "  " + (d.rule || "");
        document.getElementById("reasons").innerHTML =
          (d.reasons || []).map(function (x) { return "<li>" + x + "</li>"; }).join("");
        if (res.command && res.command.open) applyCommand(res.command);
        renderLog();
        setTimeout(pullState, 160);
      });
  });

  function applyCommand(cmd) {
    if (!cmd.state_key) return;
    var k = cmd.state_key;
    if (k.endsWith(".on")) state.values[k] = cmd.open ? "on" : "off";
    else if (k.endsWith(".lock")) state.values[k] = cmd.open ? "unlocked" : "locked";
    else if (k.endsWith(".state")) state.values[k] = cmd.open ? "running" : "idle";
    else state.values[k] = cmd.open ? "open" : "closed";
    pushState({ values: oneValue(k) });
    if (cmd.open && cmd.ttl_s) {
      clearTimeout(relockTimer);
      relockTimer = setTimeout(function () {
        if (k.endsWith(".on")) state.values[k] = "off";
        else if (k.endsWith(".lock")) state.values[k] = "locked";
        else if (k.endsWith(".state")) state.values[k] = "idle";
        else state.values[k] = "closed";
        pushState({ values: oneValue(k) });
      }, cmd.ttl_s * 1000);
    }
  }

  function resize() {
    var w = window.innerWidth, h = window.innerHeight;
    var panel = document.getElementById("panel").offsetWidth || 320;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.setViewOffset(w, h, panel / 2, 0, w, h);
    camera.updateProjectionMatrix();
    placeCamera();
  }

  window.addEventListener("resize", resize);

  function loop() {
    stepAnims();
    renderer.render(scene, camera);
    requestAnimationFrame(loop);
  }

  resize();
  loop();
  loadScene().then(function () {
    pullState();
    setInterval(pullState, 1200);
  });
})();
