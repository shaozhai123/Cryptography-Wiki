(function () {
  var rendering = false;

  function configureMermaid() {
    var scheme = document.body.getAttribute("data-md-color-scheme");
    window.mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      theme: scheme === "slate" ? "dark" : "default"
    });
  }

  if (window.mermaid) {
    configureMermaid();
  }

  function renderMermaid() {
    if (!window.mermaid || rendering) {
      return;
    }
    configureMermaid();
    var nodes = document.querySelectorAll(".mermaid:not([data-processed])");
    if (nodes.length > 0) {
      rendering = true;
      Promise.resolve(window.mermaid.run({ nodes: nodes })).finally(function () {
        rendering = false;
      });
    }
  }

  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(renderMermaid);
  } else {
    window.addEventListener("load", renderMermaid);
  }
})();
