/* DASTA GmbH · Apache-2.0 */
(() => {
  'use strict';
  const de = document.documentElement.lang.startsWith('de');
  const t = (a,b) => de?a:b;
  const root = document.getElementById('xi');
  const get = id=>root.querySelector('[data-xi="'+id+'"]');
  const input=get('input'), list=get('list'), output=get('output'), status=get('status');
  const labels = {
    sheet:t('Ausgeblendetes Blatt','Hidden sheet'),
    columns:t('Ausgeblendete Spalten','Hidden columns'),
    row:t('Ausgeblendete Zeile','Hidden row'),
    note:t('Notiz an Zelle','Cell note')
  };
  let ticket=0;
  function reset(){
    ticket++;
    input.value='';
    list.replaceChildren();
    output.hidden=true;
    status.textContent='';
  }
  async function run(source){
    reset();
    const id=ticket;
    status.textContent=t('Lokale Prüfung läuft …','Checking locally…');
    try {
      let bytes;
      if(typeof source === 'string') {
        bytes=Uint8Array.from(atob(window.DastaWorkbookSamples[source]), c=>c.charCodeAt(0)).buffer;
      } else {
        if(!source || !/\.xlsx$/i.test(source.name) || source.size>10*1024*1024) throw Error();
        bytes=await source.arrayBuffer();
      }
      const result=await window.DastaExcelInspector.inspect(bytes);
      if(id!==ticket) return;
      const count=result.findings.length;
      const prefix=source === 'example'?t('Beispiel','Example'):source==='values'?t('Kontrolldatei','Control'):t('Eigene Datei','Local file');
      status.textContent=prefix+' · '+t('Blätter: ','Sheets: ')+result.sheets+' · '+t('Hinweise: ','Findings: ')+count+
        (count>100?t(' (erste 100 angezeigt)',' (first 100 shown)'):'');
      for(const row of result.findings.slice(0,100)){
        const tr=document.createElement('tr');
        for(const value of [t('Blatt ','Sheet ')+row.sheet,labels[row.kind],row.location]){
          const td=document.createElement('td');
          td.textContent=value;
          tr.append(td);
        }
        list.append(tr);
      }
      get('table').hidden=!count;
      get('note').textContent=count ?
        t('Prüfen Sie die Fundorte in einer Kopie. Auch Inhalte auf ausgeblendeten Blättern können mit der Datei weitergegeben werden.', 'Check each location in a copy. Hidden sheets can still travel with the file.') :
        t('Keine der vier Markierungen gefunden. Prüfen Sie weitere Inhalte und Metadaten vor einer Weitergabe selbst.', 'None of the four markers found. Review other content and metadata yourself before sharing.');
      output.hidden=false;
    } catch {
      if(id===ticket) status.textContent=t('Prüfung unvollständig. Bitte eine unterstützte XLSX-Datei bis 10 MiB in einem aktuellen Browser wählen.', 'Inspection incomplete. Choose a supported XLSX file up to 10 MiB in a current browser.');
    }
  }
  input.addEventListener('change',()=>{if(input.files.length)run(input.files[0]);});
  get('pick').onclick=()=>input.click();
  get('example').onclick=()=>run('example');
  get('values').onclick=()=>run('values');
  get('reset').onclick=()=>{reset();status.textContent=t('Auswahl und Ergebnis geleert.','Selection and results cleared.');};
})();
