// Seletor de tema — extra opcional: sem JS o site segue o modo claro/escuro
// do sistema. A escolha fica só neste navegador (localStorage).
(function () {
  var raiz = document.documentElement;
  var sel = document.getElementById("tema");
  if (!sel) return;

  function salvo() {
    try { return localStorage.getItem("tema") || ""; } catch (e) { return ""; }
  }
  function aplicar(t) {
    if (t) raiz.dataset.tema = t; else delete raiz.dataset.tema;
    sel.value = t;
  }

  aplicar(salvo());
  sel.closest(".tema").hidden = false;
  sel.addEventListener("change", function () {
    try {
      if (sel.value) localStorage.setItem("tema", sel.value); else localStorage.removeItem("tema");
    } catch (e) {}
    aplicar(sel.value);
  });
  // Ao voltar com o botão do navegador, a página pode vir do cache com o tema antigo.
  window.addEventListener("pageshow", function () { aplicar(salvo()); });
})();
