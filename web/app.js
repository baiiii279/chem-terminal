(function () {
  "use strict";

  var canvas = document.getElementById("stage");
  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true });
  renderer.setPixelRatio(window.devicePixelRatio);
  renderer.shadowMap.enabled = true;

  var scene = new THREE.Scene();
  scene.background = new THREE.Color(0x14171c);
  scene.fog = new THREE.Fog(0x14171c, 22, 48);

  var camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
  var camTarget = new THREE.Vector3(1.2, 1.15, -0.6);
  var camDist = 12.0;
  var camYaw = 0.36;
  var camPitch = 0.24;

  function placeCamera() {
    var cp = Math.cos(camPitch);
    camera.position.set(
      camTarget.x + camDist * cp * Math.sin(camYaw),
      camTarget.y + camDist * Math.sin(camPitch),
      camTarget.z + camDist * cp * Math.cos(camYaw)
    );
    camera.lookAt(camTarget);
  }

  scene.add(new THREE.HemisphereLight(0xbcd2e6, 0x22262c, 1.1));
  var key = new THREE.DirectionalLight(0xfff2dd, 1.5);
  key.position.set(6, 11, 7);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.left = -12;
  key.shadow.camera.right = 12;
  key.shadow.camera.top = 12;
  key.shadow.camera.bottom = -12;
  scene.add(key);
  var fill = new THREE.DirectionalLight(0x9dc0e0, 0.45);
  fill.position.set(-8, 5, -6);
  scene.add(fill);

  var meshes = {};
  var pickedId = null;
  var pickedMesh = null;
  var state = { values: {}, people_present: [], stock: {} };
  var currentRole = null;
  var layout = { objects: [] };

  function box(w, h, d, color) {
    return new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      new THREE.MeshStandardMaterial({
        color: new THREE.Color(color),
        roughness: 0.72,
        metalness: 0.05
      })
    );
  }

  function buildRoom(room) {
    var fw = room.floor[0], fd = room.floor[1], h = room.wall_height;
    var floor = new THREE.Mesh(
      new THREE.PlaneGeometry(fw, fd),
      new THREE.MeshStandardMaterial({ color: 0x2f343b, roughness: 0.95 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    var grid = new THREE.GridHelper(Math.max(fw, fd), Math.round(Math.max(fw, fd)),
      0x3a4048, 0x2a2f36);
    grid.position.y = 0.01;
    scene.add(grid);

    var wallMat = new THREE.MeshStandardMaterial({
      color: 0x353b43, roughness: 0.92, side: THREE.DoubleSide
    });
    var back = new THREE.Mesh(new THREE.PlaneGeometry(fw, h), wallMat);
    back.position.set(0, h / 2, -fd / 2);
    scene.add(back);
    var left = new THREE.Mesh(new THREE.PlaneGeometry(fd, h), wallMat);
    left.position.set(-fw / 2, h / 2, 0);
    left.rotation.y = Math.PI / 2;
    scene.add(left);
    var right = new THREE.Mesh(new THREE.PlaneGeometry(fd, h), wallMat);
    right.position.set(fw / 2, h / 2, 0);
    right.rotation.y = -Math.PI / 2;
    scene.add(right);
  }

  function buildObject(def) {
    var g = new THREE.Group();
    var body = box(def.size[0], def.size[1], def.size[2], def.color);
    body.position.y = def.size[1] / 2;
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);

    var sash = null;
    if (def.id === "fume_hood") {
      sash = box(def.size[0] * 0.82, def.size[1] * 0.52, 0.06, "#c9d8e4");
      sash.material.transparent = true;
      sash.material.opacity = 0.32;
      sash.position.set(0, def.size[1] * 0.62, def.size[2] / 2 + 0.02);
      g.add(sash);
      var glow = box(def.size[0] * 0.78, def.size[1] * 0.36, def.size[2] * 0.8,
        "#2b3138");
      glow.position.set(0, def.size[1] * 0.62, 0);
      glow.name = "glow";
      g.add(glow);
    }

    if (def.kind === "consumable_store") {
      body.material.color = new THREE.Color("#6e5a48");
      body.material.transparent = true;
      body.material.opacity = 0.22;
      var door = box(def.size[0] * 0.96, def.size[1] * 0.92, 0.07, def.color);
      door.position.set(0, def.size[1] / 2, def.size[2] / 2 + 0.03);
      door.name = "front";
      door.castShadow = true;
      g.add(door);
      var shelf = box(def.size[0] * 0.88, 0.05, def.size[2] * 0.8, "#4a3d31");
      shelf.position.set(0, def.size[1] * 0.5, 0);
      shelf.name = "shelf";
      g.add(shelf);
      var bottles = new THREE.Group();
      bottles.name = "bottles";
      g.add(bottles);
    }

    var lever = null;
    if (def.state_key) {
      lever = box(0.16, 0.34, 0.16, "#d8a13f");
      lever.position.set(def.size[0] / 2 + 0.12, def.size[1] * 0.5, 0);
      lever.name = "lever";
      lever.castShadow = true;
      g.add(lever);
    }

    g.position.set(def.pos[0], def.pos[1], def.pos[2]);
    g.userData = { id: def.id, def: def, body: body, sash: sash, lever: lever };
    scene.add(g);
    meshes[def.id] = g;
    if (def.kind === "consumable_store") fillBottles(g);
  }

  var bottleColors = ["#c9d8e4", "#d8c9a0", "#a0c9b0", "#d8a0a0", "#b0a0d8"];

  function fillBottles(g) {
    var holder = g.getObjectByName("bottles");
    if (!holder) return;
    while (holder.children.length) holder.remove(holder.children[0]);
    var ids = Object.keys(state.stock || {}).sort();
    ids.forEach(function (id, col) {
      var count = state.stock[id] | 0;
      for (var i = 0; i < count; i++) {
        var b = box(0.17, 0.3, 0.17,
          bottleColors[col % bottleColors.length]);
        b.position.set(-0.75 + col * 0.42, 0.34 + i * 0.34, 0.62);
        b.name = "bottle-" + id + "-" + i;
        b.castShadow = true;
        b.userData.pickId = id;
        b.userData.pickLabel = "瓶 " + id;
        holder.add(b);
      }
    });
  }

  function applyLook(id) {
    var g = meshes[id];
    if (!g) return;
    var body = g.userData.body;
    var selected = (id === pickedId);
    body.material.emissive = new THREE.Color(selected ? 0x2c5f8f : 0x000000);

    var key = g.userData.def.state_key;
    var val = key ? state.values[key] : null;
    if (g.userData.sash) {
      var up = (val === "on");
      g.userData.sash.position.y = g.userData.def.size[1] * (up ? 0.98 : 0.62);
      var glow = g.getObjectByName("glow");
      if (glow) {
        glow.material.color = new THREE.Color(up ? 0x8fd6ff : 0x2b3138);
        glow.material.emissive = new THREE.Color(up ? 0x2e6a8f : 0x000000);
      }
    }
    if (g.userData.lever) {
      var on = (val === "on") || (val === "open") || (val === "unlocked");
      g.userData.lever.rotation.x = on ? -0.6 : 0.6;
      g.userData.lever.material.color = new THREE.Color(on ? 0x4caf7d : 0xd8a13f);
    }
    if (id === "cabinet") {
      var front = g.getObjectByName("front");
      var open = (val === "open");
      if (front) {
        front.position.z = g.userData.def.size[2] / 2 + 0.03 +
          (open ? 0.72 : 0);
        front.rotation.y = open ? -0.5 : 0;
        front.material.color = new THREE.Color(open ? "#8a7156"
          : g.userData.def.color);
      }
      body.material.emissive = new THREE.Color(open ? 0x2f4a38 : 0x000000);
      fillBottles(g);
    }
    if (id === "door") {
      body.material.color = new THREE.Color(val === "open" ? 0x6c8f6c : 0x9a8f7a);
    }
  }

  function refreshLooks() {
    Object.keys(meshes).forEach(applyLook);
    scene.traverse(function (o) {
      if (!o.userData || !o.userData.pickId) return;
      var on = (o === pickedMesh);
      o.material.emissive = new THREE.Color(on ? 0x2c5f8f : 0x000000);
    });
  }

  var raycaster = new THREE.Raycaster();
  var mouse = new THREE.Vector2();
  var dragging = false;
  var dragMoved = false;
  var lastX = 0, lastY = 0;

  function hitAt(event) {
    var r = canvas.getBoundingClientRect();
    mouse.x = ((event.clientX - r.left) / r.width) * 2 - 1;
    mouse.y = -((event.clientY - r.top) / r.height) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);
    var hits = raycaster.intersectObjects(scene.children, true);
    for (var i = 0; i < hits.length; i++) {
      var o = hits[i].object;
      while (o && !o.userData.id) o = o.parent;
      if (o && o.userData.id) return o;
    }
    return null;
  }

  canvas.addEventListener("pointerdown", function (e) {
    dragging = true;
    dragMoved = false;
    lastX = e.clientX;
    lastY = e.clientY;
  });

  canvas.addEventListener("pointermove", function (e) {
    if (!dragging) return;
    var dx = e.clientX - lastX, dy = e.clientY - lastY;
    if (Math.abs(dx) + Math.abs(dy) > 3) dragMoved = true;
    camYaw -= dx * 0.006;
    camPitch = Math.max(0.12, Math.min(1.15, camPitch + dy * 0.005));
    lastX = e.clientX;
    lastY = e.clientY;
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
      if (lever && bottle && owner) break;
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
      pickedId = null;
      pickedMesh = null;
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
    camDist = Math.max(6, Math.min(28, camDist + e.deltaY * 0.012));
    placeCamera();
  });

  function toggleState(key) {
    var cur = state.values[key];
    state.values[key] = (cur === "on" || cur === "open" || cur === "unlocked")
      ? (key.endsWith(".on") ? "off" : key.endsWith(".lock") ? "locked" : "closed")
      : (key.endsWith(".on") ? "on" : key.endsWith(".lock") ? "unlocked" : "open");
    pushState();
  }

  function pushState() {
    fetch("/api/state", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        values: state.values,
        people_present: state.people_present
      })
    })
      .then(function (r) { return r.json(); })
      .then(function (msg) {
        if (msg.error) { renderLog(); return; }
        state.values = msg.values;
        renderState();
        renderLog();
        refreshLooks();
      });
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
    rows.push("<tr><td>在场</td><td>" +
      (state.people_present.length ? state.people_present.join(" ") : "空") +
      "</td></tr>");
    t.innerHTML = rows.join("");
  }

  function renderLog() {
    fetch("/api/log").then(function (r) { return r.json(); })
      .then(function (d) {
        var ol = document.getElementById("log");
        var items = (d.messages || []).slice(-24).reverse().map(function (m) {
          var arrow = m.dir === "in" ? "→ 终端" : "← 终端";
          return "<li><b>" + m.type + "</b> " + arrow + " " + m.ts + "</li>";
        });
        ol.innerHTML = items.join("");
      });
  }

  function loadScene() {
    return fetch("/api/scene").then(function (r) { return r.json(); })
      .then(function (data) {
        layout = data.view || { objects: [] };
        buildRoom(layout.room || { floor: [12, 9], wall_height: 3.2 });
        (layout.objects || []).forEach(buildObject);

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
          currentRole = sel.value;
          if (!currentRole) {
            state.people_present = [];
            document.getElementById("who").textContent = "还没选人";
          } else {
            var me = (data.people || []).filter(function (p) {
              return p.card === currentRole;
            })[0];
            state.people_present = [currentRole];
            document.getElementById("who").textContent = "已刷卡：" +
              (me ? me.name : currentRole) + "（" + currentRole + "）";
          }
          state.values["people.present"] = state.people_present.slice();
          pushState();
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
        var ul = document.getElementById("reasons");
        ul.innerHTML = (d.reasons || []).map(function (x) {
          return "<li>" + x + "</li>";
        }).join("");
        if (res.command && res.command.open) {
          flashCommand(res.command);
        }
        renderLog();
        setTimeout(function () {
          fetch("/api/state").then(function (r) { return r.json(); })
            .then(function (msg) {
              state.values = msg.values;
              state.stock = msg.stock;
              renderState();
              refreshLooks();
            });
        }, 120);
      });
  });

  function flashCommand(cmd) {
    var g = meshes[cmd.target];
    if (!g) return;
    var body = g.userData.body;
    var t0 = performance.now();
    (function step() {
      var k = (performance.now() - t0) / 320;
      body.material.emissive = new THREE.Color(0x2f6a44).multiplyScalar(
        Math.max(0, 1 - k));
      if (k < 1) requestAnimationFrame(step);
      else refreshLooks();
    })();
    if (cmd.state_key) {
      state.values[cmd.state_key] = cmd.open ? "on" : "off";
      if (cmd.state_key.endsWith(".open")) {
        state.values[cmd.state_key] = cmd.open ? "open" : "closed";
      } else if (cmd.state_key.endsWith(".lock")) {
        state.values[cmd.state_key] = cmd.open ? "unlocked" : "locked";
      }
      pushState();
      if (cmd.open && cmd.ttl_s) {
        clearTimeout(relockTimer);
        relockTimer = setTimeout(function () {
          state.values[cmd.state_key] = cmd.state_key.endsWith(".on")
            ? "off" : cmd.state_key.endsWith(".lock") ? "locked" : "closed";
          pushState();
        }, cmd.ttl_s * 1000);
      }
    }
  }

  var relockTimer = null;

  function resize() {
    var w = window.innerWidth, h = window.innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    placeCamera();
  }

  window.addEventListener("resize", resize);

  function loop() {
    renderer.render(scene, camera);
    requestAnimationFrame(loop);
  }

  resize();
  loop();
  loadScene();
})();
