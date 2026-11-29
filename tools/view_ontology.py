"""Build a standalone browser view of the pinned CSO graph."""

import json
import sys
from collections import defaultdict

from src.preprocess import write_text

from .fetch_cso import DESTINATION, TOPIC_PREFIX

SCHEMA = "http://cso.kmi.open.ac.uk/schema/cso#"
RELATIONS = {
    SCHEMA + "superTopicOf": "narrower",
    SCHEMA + "relatedEquivalent": "equivalent",
}

def build_view(graph, label_predicate) -> dict:
    labels = {}
    edges = defaultdict(lambda: defaultdict(set))
    for subject, predicate, obj in graph:
        subject, predicate, target = str(subject), str(predicate), str(obj)
        if not subject.startswith(TOPIC_PREFIX):
            continue
        topic = subject.removeprefix(TOPIC_PREFIX)
        labels.setdefault(topic, None)
        if predicate == label_predicate:
            labels[topic] = target
        elif predicate in RELATIONS and target.startswith(TOPIC_PREFIX):
            neighbor = target.removeprefix(TOPIC_PREFIX)
            labels.setdefault(neighbor, None)
            relation = RELATIONS[predicate]
            edges[topic][relation].add(neighbor)
            if relation == "equivalent":
                edges[neighbor][relation].add(topic)

    return {
        "topics": {
            topic: [labels[topic], {key: sorted(values) for key, values in sorted(edges[topic].items())}]
            for topic in sorted(labels)
        },
    }


def main() -> int:
    try:
        from rdflib import Graph
        from rdflib.namespace import RDFS
    except ImportError:
        print("Install RDFLib with python -m pip install rdflib to generate the view.", file=sys.stderr)
        return 1

    if not DESTINATION.is_file():
        print("CSO dataset missing. Run python -m tools.fetch_cso first.", file=sys.stderr)
        return 1

    graph = Graph().parse(str(DESTINATION), format="nt")
    data = build_view(graph, str(RDFS.label))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    output = DESTINATION.with_suffix(".html")
    write_text(output, MAP_PAGE.replace("<!-- CSO_DATA -->", payload, 1))
    print(f"Generated {output} with {len(data['topics']):,} browsable topics.")
    return 0


MAP_PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Peta Computer Science Ontology v3.5. Data dari CSO dan Salatino dkk. (2018), dilisensikan dengan CC BY 4.0.">
  <meta name="author" content="Computer Science Ontology, Knowledge Media Institute">
  <link rel="license" href="https://creativecommons.org/licenses/by/4.0/">
  <title>Computer Science Ontology</title>
  <style>
    :root {
      font-family: 'Segoe UI', system-ui, sans-serif;
      color: #17312d;
      background: #f7faf8;
    }
    * { box-sizing: border-box; }
    body { margin: 0; overflow: hidden; }
    #map-viewport {
      position: fixed;
      inset: 0;
      overflow: hidden;
      touch-action: none;
      cursor: grab;
      user-select: none;
      background-image: radial-gradient(circle, #d8e4df 1px, transparent 1px);
      background-size: 24px 24px;
    }
    #map-viewport.dragging, #map-viewport.dragging :is(a, button) { cursor: grabbing; }
    #map {
      position: absolute;
      top: 0;
      left: 0;
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 25px;
      width: max-content;
      padding: 20px;
    }
    #map-lines { position: absolute; inset: 0; pointer-events: none; }
    #map-root, .tree-branches { position: relative; z-index: 1; }
    .tree-branches { display: flex; flex-direction: column; gap: 8px; align-items: flex-start; }
    .tree-branches.left { align-items: flex-end; }
    .tree-branch { display: flex; align-items: center; gap: 24px; }
    .tree-branches.left > .tree-branch { flex-direction: row-reverse; }
    .tree-node { display: flex; align-items: stretch; width: 142px; flex: none; border: 1px solid #b6d2cc; border-radius: 7px; background: #fff; }
    .tree-node a { flex: 1; min-width: 0; padding: 8px; text-align: center; color: #174b47; text-decoration: none; font-size: .84rem; line-height: 1.25; overflow-wrap: anywhere; border-radius: 6px; -webkit-user-drag: none; }
    .tree-node a:hover { background: #e0f1eb; }
    button { color: #075b52; font: inherit; cursor: pointer; }
    .tree-node button { border: 0; border-left: 1px solid #b6d2cc; border-radius: 0 6px 6px 0; background: #edf5f2; padding: 0 7px; }
    .tree-node button:hover, .tree-more:hover { background: #e0f1eb; }
    .tree-node.equivalent { border-style: dashed; border-color: #a94b36; }
    #map-root { border-color: #075b52; background: #075b52; }
    #map-root a { color: #fff; font-weight: 700; }
    #map-root a:hover { background: #094940; }
    .tree-more { padding: 4px 8px; border: 1px dashed #7da99f; border-radius: 7px; background: #fff; font-size: .76rem; }
    :is(a, button):focus-visible { outline: 3px solid #087b70; outline-offset: 2px; }
    #map-viewport:focus-visible { outline: 2px solid #087b70; outline-offset: -2px; }
    noscript { position: fixed; inset: 12px auto auto 12px; }
  </style>
</head>
<body>
  <main id="map-viewport" aria-label="Peta Computer Science Ontology. Geser peta atau gunakan tombol panah. Tekan Home untuk menengahkan." tabindex="0">
    <div id="map"></div>
  </main>
  <noscript>Aktifkan JavaScript untuk melihat peta ontologi.</noscript>
  <script id="cso-data" type="application/json"><!-- CSO_DATA --></script>
  <script>
    const { topics } = JSON.parse(document.getElementById("cso-data").textContent);
    const map = document.getElementById("map");
    const viewport = document.getElementById("map-viewport");
    const number = new Intl.NumberFormat("id");
    let activeTopic;
    let offsetX = 0;
    let offsetY = 0;

    function pan(x, y) {
      offsetX += x;
      offsetY += y;
      map.style.transform = `translate(${offsetX}px, ${offsetY}px)`;
    }

    const branchBatchSize = 6;
    const previews = {
      computer_science: [
        "computer_networks", "artificial_intelligence", "computer_systems",
        "data_mining", "software_engineering", "information_retrieval",
      ],
      computer_networks: ["network_security", "network_protocols"],
      artificial_intelligence: ["machine_learning", "generative_ai"],
      computer_systems: ["database", "database_systems"],
      data_mining: ["association_rules", "classification"],
      software_engineering: ["software_design", "system_testing"],
      information_retrieval: ["information_retrieval_systems", "text_processing"],
    };
    const openBranches = new Set();
    const branchLimits = new Map();

    function label(topic) {
      return topics[topic][0] || topic.replaceAll("_", " ");
    }

    function topicLink(id) {
      const link = document.createElement("a");
      link.href = "#" + encodeURIComponent(id);
      link.textContent = label(id);
      return link;
    }

    function orderedChildren(id, trail) {
      const children = (topics[id][1].narrower || []).filter(child => !trail.includes(child));
      const preview = previews[id] || [];
      return [
        ...preview.filter(child => children.includes(child)),
        ...children.filter(child => !preview.includes(child)).sort((a, b) => label(a).localeCompare(label(b))),
      ];
    }

    function branchButton(text, accessibleName, action) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = text;
      button.setAttribute("aria-label", accessibleName);
      button.addEventListener("click", action);
      return button;
    }

    function centerMap() {
      const root = document.getElementById("map-root").getBoundingClientRect();
      pan(viewport.clientWidth / 2 - root.left - root.width / 2,
          viewport.clientHeight / 2 - root.top - root.height / 2);
    }

    function connectMap(canvas, edges) {
      const bounds = map.getBoundingClientRect();
      const ratio = window.devicePixelRatio || 1;
      canvas.style.width = bounds.width + "px";
      canvas.style.height = bounds.height + "px";
      canvas.width = Math.ceil(bounds.width * ratio);
      canvas.height = Math.ceil(bounds.height * ratio);
      const context = canvas.getContext("2d");
      context.scale(ratio, ratio);
      context.lineWidth = 1.5;
      for (const { parent, child, left, equivalent } of edges) {
        const from = parent.getBoundingClientRect();
        const to = child.getBoundingClientRect();
        const start = (left ? from.left : from.right) - bounds.left;
        const end = (left ? to.right : to.left) - bounds.left;
        const top = from.top + from.height / 2 - bounds.top;
        const bottom = to.top + to.height / 2 - bounds.top;
        const middle = (start + end) / 2;
        context.strokeStyle = equivalent ? "#a94b36" : "#638e88";
        context.setLineDash(equivalent ? [4, 4] : []);
        context.beginPath();
        context.moveTo(start, top);
        context.lineTo(middle, top);
        context.lineTo(middle, bottom);
        context.lineTo(end, bottom);
        context.stroke();
      }
    }

    let renderLines = () => {};
    window.addEventListener("resize", () => renderLines());

    function renderMap(focusControl, initial = false) {
      const oldRoot = document.getElementById("map-root")?.getBoundingClientRect();
      const edges = [];
      const controls = new Map();
      const root = document.createElement("div");
      root.className = "tree-node";
      root.id = "map-root";
      root.append(topicLink(activeTopic));

      function makeColumn(left) {
        const column = document.createElement("div");
        column.className = left ? "tree-branches left" : "tree-branches";
        return column;
      }

      function addPageControl(column, key, visible, total, id) {
        if (visible >= total) return;
        const button = branchButton(
          `+ ${number.format(total - visible)} topik`,
          `Tampilkan lebih banyak subtopik ${label(id)}`,
          () => {
            branchLimits.set(key, visible + branchBatchSize);
            renderMap(key);
          },
        );
        button.className = "tree-more";
        controls.set(key, button);
        column.append(button);
      }

      function addBranch(column, parent, id, trail, left, equivalent = false) {
        const branch = document.createElement("div");
        branch.className = "tree-branch";
        const node = document.createElement("div");
        node.className = equivalent ? "tree-node equivalent" : "tree-node";
        node.append(topicLink(id));
        branch.append(node);
        column.append(branch);
        edges.push({ parent, child: node, left, equivalent });
        const path = [...trail, id];
        const key = JSON.stringify(path);
        const children = equivalent ? [] : orderedChildren(id, path);
        if (children.length === 0) return;

        const expanded = openBranches.has(key);
        const toggle = branchButton(
          expanded ? "−" : "+",
          `${expanded ? "Tutup" : "Buka"} cabang ${label(id)}`,
          () => {
            if (expanded) openBranches.delete(key);
            else openBranches.add(key);
            renderMap(key);
          },
        );
        toggle.setAttribute("aria-expanded", expanded);
        controls.set(key, toggle);
        node.append(toggle);
        if (!expanded) return;

        const descendants = makeColumn(left);
        const visible = branchLimits.get(key + ":more") ?? branchBatchSize;
        children.slice(0, visible).forEach(child => addBranch(descendants, node, child, path, left));
        addPageControl(descendants, key + ":more", visible, children.length, id);
        branch.append(descendants);
      }

      const left = makeColumn(true);
      const right = makeColumn(false);
      const trail = [activeTopic];
      const children = orderedChildren(activeTopic, trail);
      const visible = branchLimits.get("root") ?? branchBatchSize;
      children.slice(0, visible).forEach((child, index) => {
        const isLeft = index % 2 === 0;
        addBranch(isLeft ? left : right, root, child, trail, isLeft);
      });
      addPageControl(right, "root", visible, children.length, activeTopic);

      const equivalents = (topics[activeTopic][1].equivalent || []).filter(id => id !== activeTopic);
      const equivalentLimit = branchLimits.get("equivalents") ?? 3;
      equivalents.slice(0, equivalentLimit).forEach(id => addBranch(left, root, id, trail, true, true));
      if (equivalents.length > equivalentLimit) {
        const button = branchButton(
          `+ ${number.format(equivalents.length - equivalentLimit)} topik setara`,
          "Tampilkan lebih banyak topik setara",
          () => {
            branchLimits.set("equivalents", equivalentLimit + branchBatchSize);
            renderMap("equivalents");
          },
        );
        button.className = "tree-more";
        controls.set("equivalents", button);
        left.append(button);
      }

      const canvas = document.createElement("canvas");
      canvas.id = "map-lines";
      canvas.setAttribute("aria-hidden", "true");
      map.replaceChildren(canvas, left, root, right);
      renderLines = () => connectMap(canvas, edges);
      renderLines();
      if (initial) {
        centerMap();
      } else if (oldRoot) {
        const nextRoot = root.getBoundingClientRect();
        pan(oldRoot.left - nextRoot.left, oldRoot.top - nextRoot.top);
      }
      if (focusControl) (controls.get(focusControl) || root.querySelector("a")).focus({ preventScroll: true });
    }

    function followLocation(focus) {
      let id;
      try { id = decodeURIComponent(location.hash.slice(1)); } catch { id = ""; }
      const fallback = Object.hasOwn(topics, "computer_science") ? "computer_science" : Object.keys(topics)[0];
      activeTopic = Object.hasOwn(topics, id) ? id : fallback;
      openBranches.clear();
      branchLimits.clear();
      if (activeTopic === "computer_science") {
        for (const child of previews.computer_science) {
          const key = JSON.stringify([activeTopic, child]);
          openBranches.add(key);
          branchLimits.set(key + ":more", 2);
        }
      }
      renderMap(undefined, true);
      if (focus) document.getElementById("map-root").querySelector("a").focus({ preventScroll: true });
    }

    let drag;
    let ignoreClick = false;
    viewport.addEventListener("dragstart", event => event.preventDefault());
    viewport.addEventListener("pointerdown", event => {
      if (!event.isPrimary || event.button !== 0) return;
      ignoreClick = false;
      drag = { id: event.pointerId, x: event.clientX, y: event.clientY, moved: false };
    });
    viewport.addEventListener("pointermove", event => {
      if (drag?.id !== event.pointerId) return;
      const x = event.clientX - drag.x;
      const y = event.clientY - drag.y;
      if (!drag.moved) {
        if (Math.hypot(x, y) < 5) return;
        drag.moved = true;
        ignoreClick = true;
        viewport.setPointerCapture(event.pointerId);
        viewport.classList.add("dragging");
      }
      pan(x, y);
      drag.x = event.clientX;
      drag.y = event.clientY;
    });
    for (const eventName of ["pointerup", "pointercancel", "lostpointercapture"]) {
      viewport.addEventListener(eventName, event => {
        if (drag?.id !== event.pointerId) return;
        drag = undefined;
        viewport.classList.remove("dragging");
      });
    }
    viewport.addEventListener("click", event => {
      if (ignoreClick && event.detail > 0) {
        event.preventDefault();
        event.stopPropagation();
        ignoreClick = false;
      }
    }, { capture: true });

    const directions = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40] };
    viewport.addEventListener("keydown", event => {
      if (event.key === "Home") centerMap();
      else if (Object.hasOwn(directions, event.key)) pan(...directions[event.key]);
      else return;
      event.preventDefault();
    });
    window.addEventListener("hashchange", () => followLocation(true));
    followLocation(false);
  </script>
</body>
</html>
"""

if __name__ == "__main__":
    raise SystemExit(main())
