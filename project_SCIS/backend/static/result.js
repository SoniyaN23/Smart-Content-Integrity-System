
(function(){

  function getData(key){
    try { return JSON.parse(localStorage.getItem(key)); }
    catch { return null; }
  }

  const data = getData("scanResult") || {};

  const simValue = document.getElementById("similarityValue");
  simValue.textContent = (data.similarity || 0) + "%";

  const sourcesList = document.getElementById("sourcesList");
  if (Array.isArray(data.sources) && data.sources.length){
    sourcesList.innerHTML = "";
    data.sources.forEach(src=>{
      const url = src.url || src;
      const ex = src.excerpt || "";
      sourcesList.innerHTML += `
        <div style="margin-bottom:10px">
          <a href="${url}" target="_blank">${url}</a>
          <div class="muted">${ex}</div>
        </div>`;
    });
  }
  const snippetsList = document.getElementById("snippetsList");
  if (Array.isArray(data.snippets) && data.snippets.length){
    snippetsList.innerHTML = "";
    data.snippets.forEach((s,i)=>{
      snippetsList.innerHTML += `
        <div class="snippet">
          <strong>#${i+1}</strong>
          <span class="muted" style="margin-left:6px">${s.source || ""}</span>
          <div style="margin-top:6px">${s.text}</div>
        </div>`;
    });
  }

  const sugList = document.getElementById("suggestionsList");
  if (Array.isArray(data.suggestions) && data.suggestions.length){
    sugList.innerHTML = "";
    data.suggestions.forEach(s=>{
      sugList.innerHTML += `<li>${s}</li>`;
    });
  }

  const ai = data.ai_score || 0;
  const human = data.human_score || (100 - ai);

  new Chart(document.getElementById("donutChart"), {
    type: 'doughnut',
    data: {
      labels: ["AI Generated", "Human Written"],
      datasets: [{
        data: [ai, human],
        backgroundColor: ["#2563eb","#10b981"], 
        borderWidth: 0,
        hoverOffset: 4
      }]
    },
    options: {
      responsive: false,
      maintainAspectRatio: false,
      cutout: "70%",
      plugins: {
        legend: { display: false }
      }
    }
  });

  document.getElementById("newCheck").onclick = ()=>{
    localStorage.clear();
    window.location.href = "/text_check.html";
  };

  document.getElementById("downloadReport").onclick = ()=>{
    const popup = window.open("");
    popup.document.write(`
      <html><body>${document.querySelector('.container').outerHTML}</body></html>
    `);
    popup.print();
  };

})();