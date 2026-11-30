(() => {
  "use strict";
  const words = {
    ru: {
      local:"Файлы остаются на компьютере", eyebrow:"ПРОВЕРКА ТОВАРНЫХ КАТАЛОГОВ",
      hero:"Порядок в каталоге.<br><span>Без лишней сложности.</span>",
      intro:"Загрузите Excel или CSV. Fluxus Lima проверит данные, объяснит проблемы и поможет подготовить аккуратную копию.",
      point1:"Без терминала",point2:"Локальная обработка",point3:"Понятные результаты",
      chooseTask:"Что вы хотите сделать?",chooseCopy:"Выберите задачу — мы проведём вас через несколько простых шагов.",
      audit:"Проверить каталог",auditDesc:"Найти пустые поля, повторы, проблемы с ценами, остатками и характеристиками.",
      compare:"Сравнить две версии",compareDesc:"Узнать, какие товары добавились, исчезли или изменились между выгрузками.",
      template:"Проверить шаблон",templateDesc:"Сверить заполненный Excel с оригинальным шаблоном маркетплейса.",
      start:"Начать",quickTitle:"Можно начать без настроек",
      quickCopy:"Программа сама попробует распознать формат файла и названия столбцов. Дополнительные правила можно подключить позже.",
      allTasks:"Все задачи",step:"ПОШАГОВАЯ ПРОВЕРКА",files:"Выберите файлы",
      filesCopy:"Подойдут файлы Excel (.xlsx) и CSV.",drop:"Перетащите файл сюда",
      browse:"или нажмите, чтобы выбрать на компьютере",noFile:"Файл пока не выбран",
      old:"Старая версия",oldCopy:"Файл, с которого начинаем сравнение",
      new:"Новая версия",newCopy:"Файл, который нужно проверить",
      blank:"Исходный пустой шаблон",blankCopy:"Оригинальный файл из кабинета маркетплейса",
      filled:"Заполненный файл",filledCopy:"Файл, который вы собираетесь загрузить",
      select:"Выбрать файл",advanced:"Дополнительные правила",optional:"Необязательно",
      profileCopy:"Загрузите TOML-профиль, если у вас уже настроены свои столбцы и правила. Без него используются стандартные проверки.",
      profile:"Профиль правил (.toml)",noProfile:"Профиль не выбран",choose:"Выбрать",
      run:"Запустить проверку",localNote:"Файлы не отправляются в интернет",
      how:"Как это работает",how1:"Вы выбираете файл или пару файлов.",
      how2:"Fluxus Lima проверяет их на вашем компьютере.",
      how3:"Вы получаете список проблем и следующие шаги.",privacy:"Исходные файлы не изменяются.",
      result:"РЕЗУЛЬТАТ",resultTitle:"Проверка завершена",findings:"Что мы нашли",
      repairTitle:"Можно аккуратно исправить часть замечаний",
      repairCopy:"Найдем лишние пробелы в значениях. Исходный файл останется нетронутым.",
      preview:"Посмотреть исправления",quickFix:"Быстрая очистка",apply:"Создать исправленную копию",
      next:"Исправьте замечания в копии файла и запустите проверку повторно.",
      another:"Проверить другой файл",footer:"Локальная проверка данных · без облачной загрузки",
      checking:"Проверяем файл…",comparing:"Сравниваем файлы…",matching:"Сверяем шаблон…",
      auditSubtitle:"Проверка файла:",compareSubtitle:"Сравнение завершено:",templateSubtitle:"Шаблон:",
      clean:"Замечаний по выбранным проверкам не найдено.",issues:"Есть замечания, которые стоит проверить.",
      errors:"Ошибки",warnings:"Предупреждения",rows:"Проверено строк",added:"Добавлено",
      removed:"Удалено",updated:"Изменено",unchanged:"Без изменений",templateSheets:"Листов в шаблоне",
      candidateSheets:"Листов в файле",pass:"Без ошибок",error:"Ошибка",warning:"Предупреждение",
      row:"Строка",column:"Столбец",noFindings:"Отлично! Замечаний нет.",count:"замечаний",
      compareNote:"Сравнение не меняет ни один из двух файлов. Значения товаров скрыты в отчёте.",
      templateNote:"Проверена структура книги и заголовки. Содержимое товарных ячеек не включается в отчёт.",
      noTrim:"Лишних пробелов в значениях не найдено.",trimCount:"Можно убрать пробелы в ячейках:",
      truncated:"Показаны только первые 100 примеров.",before:"Было",after:"Станет",
      confirmQuick:"Будет создана отдельная копия файла. Исходник останется без изменений. Продолжить?",
      confirmApply:"Создать отдельную исправленную копию? Исходный файл не изменится.",
      downloaded:"Исправленная копия загружена в браузер.",noChanges:"Изменений не найдено — копия не создавалась.",
      quickDone:"Готово. Исправленная копия создана; исходный файл не изменён.",
      failure:"Не удалось выполнить проверку.",fileRequired:"Выберите файл перед запуском.",
      oldRequired:"Выберите старую и новую версии.",templateRequired:"Выберите исходный шаблон и заполненный файл.",
      chooseFileError:"Выберите поддерживаемый файл .csv или .xlsx.",
      chooseXlsxError:"Для проверки шаблона нужны два файла .xlsx.",
      serverError:"Не удалось связаться с локальным приложением. Убедитесь, что окно Fluxus Lima ещё открыто.",
      manually:"Остальные ошибки нужно проверить вручную.",
      codes:{
        empty_sku:"Пустой артикул",duplicate_sku:"Повторяющийся артикул",duplicate_barcode:"Повторяющийся штрихкод",
        invalid_price:"Цена указана не числом",negative_price:"Отрицательная цена",invalid_stock:"Остаток указан не числом",
        negative_stock:"Отрицательный остаток",fractional_stock:"Дробный остаток",missing_required_value:"Не заполнено обязательное поле",
        missing_required_column:"Нет обязательного столбца",invalid_gtin_checksum:"Некорректная контрольная цифра штрихкода",
        unrecognized_gtin_format:"Необычный формат штрихкода",invalid_allowed_value:"Значение отсутствует в заданном справочнике",
        missing_allowed_values_column:"Нет столбца для проверки справочника",
        missing_category_required_value:"Не заполнена характеристика для этой категории",
        missing_category_required_column:"Нет столбца для характеристики категории",
        missing_category_column:"Не найден столбец категории",missing_category_value:"Не указана категория товара",
        row_column_count_mismatch:"В строке отличается число ячеек",missing_worksheet:"Не найден лист из исходного шаблона",
        extra_worksheet:"В книге появился дополнительный лист",reordered_worksheets:"Изменён порядок листов",
        missing_product_worksheet:"Не найден лист с товарами",changed_product_headers:"Изменены заголовки или порядок столбцов"
      }
    },
    en: {
      invalidUpload:"Check the selected files and profile. CSV, XLSX, and TOML profiles are supported.",
      processingFailed:"The file could not be processed. Check its format and contents.",
      uploadLimit:"The file or request exceeds the supported size limit.",
      local:"Your files stay on this computer",eyebrow:"PRODUCT CATALOG QUALITY CHECKS",
      hero:"A clearer catalog.<br><span>Without the complexity.</span>",
      intro:"Choose an Excel or CSV file. Fluxus Lima checks the data, explains issues, and helps you prepare a clean copy.",
      point1:"No command line",point2:"Local processing",point3:"Clear results",
      chooseTask:"What would you like to do?",chooseCopy:"Choose a task and follow a few simple steps.",
      audit:"Check a catalog",auditDesc:"Find empty fields, duplicates, and problems with prices, stock, and attributes.",
      compare:"Compare two versions",compareDesc:"See which products were added, removed, or changed between exports.",
      template:"Check a template",templateDesc:"Compare a completed Excel workbook with the original marketplace template.",
      start:"Get started",quickTitle:"Start without configuration",
      quickCopy:"Fluxus Lima will try to recognize the file format and column names automatically. You can add custom rules later.",
      allTasks:"All tasks",step:"STEP-BY-STEP CHECK",files:"Choose files",
      filesCopy:"Excel (.xlsx) and CSV files are supported.",drop:"Drop a file here",
      browse:"or click to browse your computer",noFile:"No file selected",old:"Older version",
      oldCopy:"The file to compare from",new:"Newer version",newCopy:"The file you want to check",
      blank:"Original blank template",blankCopy:"The original file from your marketplace account",
      filled:"Completed workbook",filledCopy:"The file you are preparing to upload",
      select:"Choose file",advanced:"Advanced rules",optional:"Optional",
      profileCopy:"Add a TOML profile if you already have custom columns and rules. Standard checks are used otherwise.",
      profile:"Rules profile (.toml)",noProfile:"No profile selected",choose:"Browse",
      run:"Run check",localNote:"Files are not sent to the internet",how:"How it works",
      how1:"Choose one file or a pair of files.",how2:"Fluxus Lima checks them on your computer.",
      how3:"Review the findings and suggested next steps.",privacy:"Your original files are never changed.",
      result:"RESULT",resultTitle:"Check completed",findings:"What we found",
      repairTitle:"Some simple issues can be cleaned up",
      repairCopy:"Find extra spaces around cell values. Your original file stays untouched.",
      preview:"Preview changes",quickFix:"Quick cleanup",apply:"Create cleaned copy",
      next:"Fix the findings in a copy of the file, then run the check again.",
      another:"Check another file",footer:"Local data checks · no cloud upload",
      checking:"Checking file…",comparing:"Comparing files…",matching:"Checking template…",
      auditSubtitle:"Checked file:",compareSubtitle:"Comparison completed:",templateSubtitle:"Template:",
      clean:"No issues were found by the selected checks.",issues:"Some findings need your attention.",
      errors:"Errors",warnings:"Warnings",rows:"Rows checked",added:"Added",removed:"Removed",
      updated:"Updated",unchanged:"Unchanged",templateSheets:"Template sheets",candidateSheets:"Workbook sheets",
      pass:"No errors",error:"Error",warning:"Warning",row:"Row",column:"Column",
      noFindings:"Great! No findings.",count:"findings",
      compareNote:"Neither source file was changed. Product values are hidden in the report.",
      templateNote:"Workbook structure and headers were checked. Product cell values are not included in the report.",
      noTrim:"No extra spaces were found in cell values.",trimCount:"Whitespace can be removed from cells:",
      truncated:"Only the first 100 examples are shown.",before:"Before",after:"After",
      confirmQuick:"A separate copy will be created. Your original file will not change. Continue?",
      confirmApply:"Create a separate cleaned copy? Your original file will not change.",
      downloaded:"The cleaned copy has been downloaded in your browser.",
      noChanges:"No changes were found, so no copy was created.",
      quickDone:"Done. A cleaned copy was created; the original file was not changed.",
      failure:"The check could not be completed.",fileRequired:"Choose a file before running the check.",
      oldRequired:"Choose both the older and newer versions.",
      templateRequired:"Choose both the original template and the completed workbook.",
      chooseFileError:"Choose a supported .csv or .xlsx file.",
      chooseXlsxError:"Template checks require two .xlsx files.",
      serverError:"Could not reach the local app. Make sure the Fluxus Lima window is still open.",
      manually:"Other findings need to be reviewed manually.",
      codes:{
        empty_sku:"Empty product SKU",duplicate_sku:"Duplicate product SKU",duplicate_barcode:"Duplicate barcode",
        invalid_price:"Price is not a valid number",negative_price:"Negative price",invalid_stock:"Stock is not a valid number",
        negative_stock:"Negative stock",fractional_stock:"Fractional stock quantity",missing_required_value:"A required value is missing",
        missing_required_column:"A required column is missing",invalid_gtin_checksum:"Invalid barcode check digit",
        unrecognized_gtin_format:"Unrecognized barcode format",invalid_allowed_value:"Value is not in the configured list",
        missing_allowed_values_column:"Configured list column is missing",
        missing_category_required_value:"A required attribute for this category is missing",
        missing_category_required_column:"A required category attribute column is missing",
        missing_category_column:"Category column was not found",missing_category_value:"Product category is missing",
        row_column_count_mismatch:"Row has a different number of cells",missing_worksheet:"A worksheet from the original template is missing",
        extra_worksheet:"An extra worksheet was found",reordered_worksheets:"Worksheet order has changed",
        missing_product_worksheet:"Product worksheet was not found",changed_product_headers:"Product headers or column order have changed"
      }
    }
  };

  let lang="ru", task=null, auditFile=null, preview=null, lastResult=null, busy=false;
  const $=(id)=>document.getElementById(id);
  const t=(key)=>words[lang][key] ?? key;
  const esc=(v)=>String(v ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

  function setLanguage(next) {
    lang=next==="en"?"en":"ru"; document.documentElement.lang=lang;
    try{localStorage.setItem("fluxus-lima-language",lang);}catch(_){}
    document.querySelectorAll("[data-i18n]").forEach(el=>{
      const key=el.dataset.i18n; if(words[lang][key]!==undefined) el.innerHTML=words[lang][key];
    });
    document.querySelectorAll(".language-button").forEach(el=>{
      const active=el.dataset.lang===lang;el.classList.toggle("active",active);el.setAttribute("aria-pressed",active?"true":"false");
    });
    if(task){$("workspaceTitle").textContent=t(task);$("workspaceCopy").textContent=t(task+"Desc");$("runButton").querySelector("[data-i18n]").textContent=t("run");}
    if(lastResult) renderReport(lastResult.kind,lastResult.report);
    if(preview) renderPreview(preview);
  }
  function showTask(next) {
    task=next;auditFile=null;preview=null;resetResult();
    $("homeView").classList.add("hidden");$("workspaceView").classList.remove("hidden");
    $("auditFields").classList.toggle("hidden",next!=="audit");
    $("compareFields").classList.toggle("hidden",next!=="compare");
    $("templateFields").classList.toggle("hidden",next!=="template");
    $("workspaceTitle").textContent=t(next);
    $("workspaceCopy").textContent=t(next+"Desc");
    $("runButton").querySelector("[data-i18n]").textContent=t("run");
    window.scrollTo({top:0,behavior:"smooth"});
  }
  function home() {
    task=null;$("workspaceView").classList.add("hidden");$("homeView").classList.remove("hidden");resetResult();
    window.scrollTo({top:0,behavior:"smooth"});
  }
  function resetResult() {
    $("resultSection").classList.add("hidden");$("repairSection").classList.add("hidden");
    $("repairPreview").classList.add("hidden");$("applyRepairButton").classList.add("hidden");
    $("repairMessage").textContent="";$("formError").classList.add("hidden");preview=null;lastResult=null;
  }
  function bindFile(inputId,labelId,empty="select") {
    $(inputId).addEventListener("change",()=>{
      const f=$(inputId).files?.[0];$(labelId).textContent=f?f.name:t(empty);resetResult();
    });
  }
  function addProfile(form) {
    const file=$("profileFile").files?.[0];if(file)form.append("profile",file,file.name);
  }
  async function request(url,form) {
    const response=await fetch(url,{method:"POST",headers:{"X-Fluxus-Token":window.FLUXUS_TOKEN||""},body:form,credentials:"same-origin",cache:"no-store"});
    let data;try{data=await response.json();}catch(_){throw new Error(t("failure"));}
    if(!response.ok||!data.ok)throw new Error((data.error_code&&words[lang][data.error_code])?t(data.error_code):(data.error||t("failure")));return data;
  }
  function currentForm() {
    const form=new FormData();
    if(task==="audit") {
      const file=$("auditFile").files?.[0];if(!file)throw new Error(t("fileRequired"));
      if(!/\.(csv|xlsx)$/i.test(file.name))throw new Error(t("chooseFileError"));
      form.append("file",file,file.name);addProfile(form);return {url:"/api/audit",form,busy:"checking"};
    }
    if(task==="compare") {
      const a=$("baselineFile").files?.[0],b=$("candidateFile").files?.[0];
      if(!a||!b)throw new Error(t("oldRequired"));
      if(![a.name,b.name].every(n=>/\.(csv|xlsx)$/i.test(n)))throw new Error(t("chooseFileError"));
      form.append("baseline",a,a.name);form.append("candidate",b,b.name);addProfile(form);
      return {url:"/api/compare",form,busy:"comparing"};
    }
    const a=$("templateFile").files?.[0],b=$("filledTemplateFile").files?.[0];
    if(!a||!b)throw new Error(t("templateRequired"));
    if(![a.name,b.name].every(n=>/\.xlsx$/i.test(n)))throw new Error(t("chooseXlsxError"));
    form.append("template",a,a.name);form.append("candidate",b,b.name);addProfile(form);
    return {url:"/api/template",form,busy:"matching"};
  }
  async function run() {
    if(busy)return;$("formError").classList.add("hidden");resetResult();
    let action;try{action=currentForm();}catch(e){showError(e.message);return;}
    busy=true;$("runButton").disabled=true;$("runButton").querySelector("[data-i18n]").textContent=t(action.busy);
    $("runButton").querySelector("[aria-hidden]").textContent="…";
    try {const data=await request(action.url,action.form);renderReport(data.kind,data.report);}
    catch(e){showError(e instanceof TypeError?t("serverError"):(e.message||t("failure")));}
    finally{busy=false;$("runButton").disabled=false;$("runButton").querySelector("[data-i18n]").textContent=t("run");$("runButton").querySelector("[aria-hidden]").textContent="→";}
  }
  function showError(text){$("formError").textContent=text;$("formError").classList.remove("hidden");}
  function renderMetric(v,label,style){return '<div class="metric '+(style||"")+'"><strong>'+esc(v)+'</strong><span>'+esc(label)+'</span></div>';}
  function issueName(item){return words[lang].codes[item.code]||item.message||item.code||t("error");}
  function renderFindings(items) {
    $("findingCount").textContent=items.length+" "+t("count");
    if(!items.length){$("findings").innerHTML='<div class="empty-findings">'+esc(t("noFindings"))+"</div>";return;}
    let html="";
    items.slice(0,250).forEach(item=>{
      const warn=item.severity==="warning";
      const meta=[item.row?t("row")+" "+item.row:"",item.column?t("column")+": "+item.column,item.sheet||""].filter(Boolean).join(" · ");
      html+='<article class="finding '+(warn?"warning":"")+'"><span class="finding-severity" aria-hidden="true"></span>';
      html+="<div><strong>"+esc(issueName(item))+"</strong><p>"+esc(item.code&&item.message&&item.code!==item.message?item.message:"")+"</p></div>";
      html+='<span class="finding-meta">'+esc(meta||(warn?t("warning"):t("error")))+"</span></article>";
    });
    if(items.length>250)html+='<p class="finding-meta">+ '+(items.length-250)+"</p>";
    $("findings").innerHTML=html;
  }
  function renderReport(kind,report) {
    lastResult={kind,report};
    $("resultSection").classList.remove("hidden");
    const s=report.summary||{}, items=kind==="comparison"?(report.candidate_quality?.issues||[]):(report.issues||[]);
    const errors=kind==="comparison"?Number(s.candidate_quality_errors??s.errors??0):Number(s.errors||0);
    const warnings=kind==="comparison"?Number(s.candidate_quality_warnings??s.warnings??0):Number(s.warnings||0);
    $("resultStatus").textContent=errors+warnings===0?t("pass"):t("issues");
    $("resultStatus").classList.toggle("has-errors",errors>0);
    $("resultSubtitle").textContent=kind==="audit"?t("auditSubtitle")+" "+(report.source||""):
      kind==="comparison"?t("compareSubtitle")+" "+report.baseline+" → "+report.candidate:t("templateSubtitle")+" "+report.template;
    let metrics=[];
    if(kind==="audit"){
      metrics=[renderMetric(s.errors||0,t("errors"),"error"),renderMetric(s.warnings||0,t("warnings"),"warning"),
        renderMetric(s.rows_checked||0,t("rows")),renderMetric(Math.max(0,(s.rows_checked||0)-(s.errors||0)),t("pass"),"success")];
      auditFile=$("auditFile").files?.[0]||null;$("repairSection").classList.toggle("hidden",!auditFile);$("resultNotice").classList.add("hidden");
    }else if(kind==="comparison"){
      metrics=[renderMetric(s.added||0,t("added"),"success"),renderMetric(s.removed||0,t("removed"),"error"),
        renderMetric(s.updated||0,t("updated"),"warning"),renderMetric(s.unchanged||0,t("unchanged"))];
      $("resultNotice").textContent=t("compareNote");$("resultNotice").classList.remove("hidden");$("repairSection").classList.add("hidden");
    }else{
      metrics=[renderMetric(s.errors||0,t("errors"),"error"),renderMetric(s.warnings||0,t("warnings"),"warning"),
        renderMetric(s.template_sheets||0,t("templateSheets")),renderMetric(s.candidate_sheets||0,t("candidateSheets"))];
      $("resultNotice").textContent=t("templateNote");$("resultNotice").classList.remove("hidden");$("repairSection").classList.add("hidden");
    }
    $("metrics").innerHTML=metrics.join("");renderFindings(items);
    window.scrollTo({top:$("resultSection").getBoundingClientRect().top+window.scrollY-18,behavior:"smooth"});
  }
  function repairForm() {
    if(!auditFile)throw new Error(t("fileRequired"));const f=new FormData();f.append("file",auditFile,auditFile.name);addProfile(f);return f;
  }
  function renderPreview(p) {
    preview=p;$("repairPreview").classList.remove("hidden");
    if(!p.total_changes){$("repairPreview").innerHTML='<div class="empty-findings">'+esc(t("noTrim"))+"</div>";$("applyRepairButton").classList.add("hidden");return;}
    let rows="";(p.examples||[]).forEach(x=>{rows+="<tr><td>"+esc(x.row)+"</td><td>"+esc(x.column)+"</td><td class=\"before\">"+esc(x.before)+"</td><td class=\"after\">"+esc(x.after)+"</td></tr>";});
    let html='<p class="repair-message">'+esc(t("trimCount"))+" <strong>"+p.total_changes+"</strong></p>";
    html+="<table><thead><tr><th>"+esc(t("row"))+"</th><th>"+esc(t("column"))+"</th><th>"+esc(t("before"))+"</th><th>"+esc(t("after"))+"</th></tr></thead><tbody>"+rows+"</tbody></table>";
    if(p.examples_truncated)html+='<p class="repair-message">'+esc(t("truncated"))+"</p>";
    $("repairPreview").innerHTML=html;$("applyRepairButton").classList.remove("hidden");
  }
  async function previewRepair() {
    $("previewRepairButton").disabled=true;$("repairMessage").textContent="";
    try{const data=await request("/api/repairs/preview",repairForm());renderPreview(data.preview);}
    catch(e){$("repairMessage").textContent=e.message||t("failure");}
    finally{$("previewRepairButton").disabled=false;}
  }
  async function applyRepair(confirmed) {
    if(!confirmed&&!window.confirm(t("confirmApply")))return;
    $("applyRepairButton").disabled=true;$("quickRepairButton").disabled=true;
    try{
      const data=await request("/api/repairs/apply",repairForm());
      if(!data.result.changes){$("repairMessage").textContent=t("noChanges");return;}
      const response=await fetch("/api/download/"+encodeURIComponent(data.download_id),{
        headers:{"X-Fluxus-Token":window.FLUXUS_TOKEN||""},credentials:"same-origin",cache:"no-store"
      });
      if(!response.ok)throw new Error(t("failure"));
      const blob=await response.blob(),url=URL.createObjectURL(blob),link=document.createElement("a");
      link.href=url;link.download=data.result.filename;document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
      $("repairMessage").textContent=t("downloaded")+" "+t("manually");
    }catch(e){$("repairMessage").textContent=e.message||t("failure");}
    finally{$("applyRepairButton").disabled=false;$("quickRepairButton").disabled=false;}
  }
  async function quickRepair() {
    if(!window.confirm(t("confirmQuick")))return;
    try{
      if(!preview || !preview.total_changes){const p=await request("/api/repairs/preview",repairForm());preview=p.preview;if(!preview.total_changes){$("repairMessage").textContent=t("noTrim");return;}}
      await applyRepair(true);
      if($("repairMessage").textContent===t("downloaded")+" "+t("manually"))$("repairMessage").textContent=t("quickDone");
    }catch(e){$("repairMessage").textContent=e.message||t("failure");}
  }
  function initDropZone() {
    const zone=document.querySelector(".upload-zone");
    ["dragenter","dragover"].forEach(n=>zone.addEventListener(n,e=>{e.preventDefault();zone.classList.add("dragover");}));
    ["dragleave","drop"].forEach(n=>zone.addEventListener(n,e=>{e.preventDefault();zone.classList.remove("dragover");}));
    zone.addEventListener("drop",e=>{
      const file=e.dataTransfer?.files?.[0];if(!file)return;
      const transfer=new DataTransfer();transfer.items.add(file);$("auditFile").files=transfer.files;
      $("auditFileName").textContent=file.name;resetResult();
    });
  }
  function init() {
    let saved="ru";try{saved=localStorage.getItem("fluxus-lima-language")||"ru";}catch(_){}
    setLanguage(saved);$("appVersion").textContent="· v0.1.0a1";
    document.querySelectorAll(".language-button").forEach(b=>b.addEventListener("click",()=>setLanguage(b.dataset.lang)));
    document.querySelectorAll("[data-task]").forEach(b=>b.addEventListener("click",()=>showTask(b.dataset.task)));
    $("backButton").addEventListener("click",home);$("newTaskButton").addEventListener("click",home);
    $("runButton").addEventListener("click",run);$("previewRepairButton").addEventListener("click",previewRepair);
    $("applyRepairButton").addEventListener("click",()=>applyRepair(false));$("quickRepairButton").addEventListener("click",quickRepair);
    [["auditFile","auditFileName","noFile"],["baselineFile","baselineFileName"],["candidateFile","candidateFileName"],
      ["templateFile","templateFileName"],["filledTemplateFile","filledTemplateFileName"],["profileFile","profileFileName","noProfile"]]
      .forEach(args=>$(args[0]).addEventListener("change",()=>{
        const f=$(args[0]).files?.[0];$(args[1]).textContent=f?f.name:t(args[2]||"select");resetResult();
      }));
    initDropZone();
    if(window.FLUXUS_TOKEN)fetch("/api/health",{headers:{"X-Fluxus-Token":window.FLUXUS_TOKEN},credentials:"same-origin"}).catch(()=>{});
  }
  document.addEventListener("DOMContentLoaded",init);
})();