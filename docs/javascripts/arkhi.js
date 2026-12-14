/* Diagramas Mermaid no celular: em vez de encolher até ficar ilegível, o
   diagrama mantém uma largura mínima e o bloco rola na horizontal.
   O Mermaid desenha dentro de um shadow DOM fechado e recria o elemento ao
   renderizar, então a rolagem é feita por um invólucro ao redor de cada
   diagrama, reaplicado sempre que um diagrama novo aparece. */
function envolverDiagramas() {
  document.querySelectorAll(".mermaid").forEach((diagrama) => {
    const pai = diagrama.parentElement;
    if (!pai || pai.classList.contains("arkhi-mermaid-scroll")) return;
    const envolucro = document.createElement("div");
    envolucro.className = "arkhi-mermaid-scroll";
    envolucro.tabIndex = 0;
    envolucro.setAttribute("role", "group");
    envolucro.setAttribute("aria-label", "Diagrama (role na horizontal se necessário)");
    pai.insertBefore(envolucro, diagrama);
    envolucro.appendChild(diagrama);
  });
}

let agendado = false;
new MutationObserver(() => {
  if (agendado) return;
  agendado = true;
  requestAnimationFrame(() => {
    agendado = false;
    envolverDiagramas();
  });
}).observe(document.body, { childList: true, subtree: true });

document$.subscribe(envolverDiagramas);
