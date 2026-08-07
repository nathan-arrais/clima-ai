const riskColors = {
  safe: "#1f7a4d",
  attention: "#a16207",
  alert: "#c2410c",
  critical: "#b91c1c"
};

const riskOrder = {
  safe: 0,
  attention: 1,
  alert: 2,
  critical: 3
};

const spectralImageCacheKey = "local-cloud-selection-v2";
const languageStorageKey = "techguard-language";

const i18n = {
  pt: {
    "document.title": "TechGuard Climate AI | Sala de Situação",
    "brand.title": "Inteligência climática municipal",
    "brand.subtitle": "Nowcasting de enchentes, sensoriamento orbital e alerta operacional",
    "status.loading": "Carregando operação...",
    "status.globalRisk": "Risco geral: {risk}",
    "header.updated": "Última inferência",
    "header.pending": "Atualização pendente",
    "language.next": "EN",
    "language.action": "Translate",
    "language.aria": "Translate page to English",
    "overview.title": "Municípios",
    "overview.subtitle": "3 frentes monitoradas",
    "city.selector": "Selecionar município",
    "data.demo.label": "Dados demonstrativos",
    "data.demo.description": "Sensores simulados em JSONL local e bases oficiais representadas por cache local; sem ingestão em tempo real.",
    "data.sentinel.label": "Sentinel-2 limpo recente",
    "data.sentinel.description": "Índices calculados com bandas reais Sentinel-2 L2A. Não é tempo real: a aplicação prioriza uma cena recente com menor nuvem local e mostra a data usada.",
    "data.model.label": "Mini U-RNN executado no servidor",
    "data.model.description": "A camada de nowcasting não é um valor em cache: o Mini U-RNN (ConvGRU) é carregado em PyTorch e executado em CPU a cada requisição, forçado pela chuva observada do município.",
    "data.model.unavailable": "Modelo indisponível",
    "map.title": "Mapa operacional",
    "map.defaultCaption": "Três cenários municipais monitorados",
    "map.layers": "Camadas e índices do mapa operacional",
    "map.canvas": "Mapa satelital do município selecionado",
    "map.imageAlt": "{mode} calculado para {city}",
    "map.error": "Não foi possível carregar a cena Sentinel-2 selecionada.",
    "map.indexLegend": "cálculo real Sentinel-2",
    "map.loadingScene": "Buscando cena Sentinel-2 com menor nuvem local...",
    "map.sceneUnavailable": "Cena Sentinel-2 indisponível no momento.",
    "map.localCloud": "nuvem local {cloud}",
    "map.sceneCloud": "nuvens da cena {cloud}",
    "map.attribution": "Sentinel-2 L2A via {provider}",
    "map.sceneFallback": "Cena Sentinel-2",
    "selection.clearestRecent": "Cena menos nublada recente",
    "selection.latest": "Cena mais recente disponível",
    "ai.title": "Nowcasting U‑RNN",
    "ai.statusDefault": "Nowcasting",
    "ai.operationalSignal": "Sinal operacional",
    "ai.confidence": "Confiança operacional",
    "ai.depth": "Profundidade prevista",
    "ai.horizon": "Horizonte",
    "ai.rain24h": "Chuva 24 h",
    "ai.trend": "Tendência",
    "ai.mapAlt": "Mapa de profundidade previsto pelo Mini U-RNN para {city}",
    "ai.mapCaption": "Lâmina d'água prevista na grade 128 x 128",
    "ai.floodedArea": "Área alagada",
    "ai.totalRain": "Chuva no forçamento",
    "ai.staticMaps": "Mapas estáticos",
    "ai.inference": "Inferência",
    "ai.liveBadge": "modelo ao vivo",
    "ai.fallbackBadge": "contingência",
    "ai.fallbackNotice": "O Mini U-RNN não pôde ser executado neste ambiente. Os valores abaixo vêm do arquivo local de contingência e não são saída de modelo.",
    "ai.legendTitle": "Profundidade (m)",
    "mobile.title": "Alerta móvel",
    "mobile.status": "Interface simulada",
    "summary.risk": "Sinal de risco",
    "summary.depth": "Profundidade",
    "summary.confidence": "Confiança do modelo",
    "summary.rain1h": "Chuva 1 h",
    "summary.river": "Nível hídrico",
    "summary.sensors": "Sensores online",
    "summary.signal": "RSSI médio",
    "summary.horizon": "Horizonte",
    "summary.aria": "Indicadores operacionais",
    "alert.title": "Alerta ativo",
    "alert.waiting": "Aguardando seleção",
    "alert.event": "Possível enchente urbana",
    "alert.capSeverity": "Severidade CAP",
    "alert.urgency": "Urgência",
    "alert.certainty": "Certeza",
    "alert.start": "Início",
    "alert.expires": "Expira",
    "alert.action": "Ação",
    "alert.area": "Área",
    "alert.validity": "Validade",
    "alert.telegramSend": "Enviar Telegram",
    "alert.telegramSending": "Enviando alerta pelo Telegram...",
    "alert.telegramSent": "Alerta enviado pelo Telegram.",
    "alert.telegramError": "Falha ao enviar pelo Telegram.",
    "pipeline.title": "Pipeline",
    "pipeline.subtitle": "Entrada até alerta",
    "pipeline.input": "Entrada",
    "pipeline.validation": "Validação",
    "pipeline.enrichment": "Enriquecimento",
    "pipeline.classification": "Classificação",
    "pipeline.alert": "Alerta",
    "evidence.title": "Evidências e origem dos dados",
    "evidence.subtitle": "Simulação, cache local e bases oficiais modeladas",
    "origin.panel": "Resumo da origem dos dados",
    "table.source": "Fonte",
    "table.indicator": "Indicador",
    "table.value": "Valor",
    "table.risk": "Risco",
    "table.origin": "Origem",
    "table.detail": "Detalhe",
    "assistant.widget": "Assistente climático",
    "assistant.button": "Clima AI",
    "assistant.kicker": "Gemini conectado ao painel",
    "assistant.title": "Assistente climático",
    "assistant.close": "Fechar assistente",
    "assistant.context": "Município atual: {city} · {risk} · {minutes} min",
    "assistant.welcome": "Sou o assistente do TechGuard Climate AI. Posso explicar o risco do município selecionado, a origem dos dados, os índices Sentinel-2 e o nowcasting gerado pelo Mini U-RNN.",
    "assistant.loading": "Analisando evidências, fontes e bases do painel...",
    "assistant.suggestions": "Perguntas rápidas",
    "assistant.suggestion.risk": "Risco atual",
    "assistant.suggestion.sources": "Bases e origem",
    "assistant.suggestion.indices": "Índices Sentinel",
    "assistant.question.risk": "Explique o risco atual de {cidade}.",
    "assistant.question.sources": "Quais dados são simulados e quais bases alimentam a aplicação?",
    "assistant.question.indices": "Como interpretar RGB, NDVI, NDWI, MNDWI e NDBI neste painel?",
    "assistant.placeholder": "Pergunte sobre risco, fontes ou índices...",
    "assistant.inputLabel": "Mensagem para o assistente",
    "assistant.send": "Enviar",
    "error.state": "Falha ao carregar estado da aplicação.",
    "error.chat": "Falha ao consultar o assistente."
  },
  en: {
    "document.title": "TechGuard Climate AI | Situation Room",
    "brand.title": "Municipal climate intelligence",
    "brand.subtitle": "Flood nowcasting, orbital sensing and operational alerts",
    "status.loading": "Loading operation...",
    "status.globalRisk": "Overall risk: {risk}",
    "header.updated": "Last inference",
    "header.pending": "Update pending",
    "language.next": "PT",
    "language.action": "Traduzir",
    "language.aria": "Traduzir página para português",
    "overview.title": "Municipalities",
    "overview.subtitle": "3 monitored fronts",
    "city.selector": "Select municipality",
    "data.demo.label": "Demonstration data",
    "data.demo.description": "Simulated sensors in local JSONL and official sources represented by local cache; no real-time ingestion.",
    "data.sentinel.label": "Recent clean Sentinel-2",
    "data.sentinel.description": "Indices calculated with real Sentinel-2 L2A bands. This is not real time: the app prioritizes a recent scene with lower local cloud cover and shows the date used.",
    "data.model.label": "Mini U-RNN running on the server",
    "data.model.description": "The nowcasting layer is not a cached value: the Mini U-RNN (ConvGRU) is loaded in PyTorch and run on CPU for every request, forced by the rainfall observed in the municipality.",
    "data.model.unavailable": "Model unavailable",
    "map.title": "Operational map",
    "map.defaultCaption": "Three monitored municipal scenarios",
    "map.layers": "Operational map layers and indices",
    "map.canvas": "Satellite map of the selected municipality",
    "map.imageAlt": "{mode} calculated for {city}",
    "map.error": "The selected Sentinel-2 scene could not be loaded.",
    "map.indexLegend": "real Sentinel-2 calculation",
    "map.loadingScene": "Searching Sentinel-2 scene with lower local cloud cover...",
    "map.sceneUnavailable": "Sentinel-2 scene unavailable at the moment.",
    "map.localCloud": "local cloud {cloud}",
    "map.sceneCloud": "scene clouds {cloud}",
    "map.attribution": "Sentinel-2 L2A via {provider}",
    "map.sceneFallback": "Sentinel-2 scene",
    "selection.clearestRecent": "Recent least-cloudy scene",
    "selection.latest": "Latest available scene",
    "ai.title": "U‑RNN nowcasting",
    "ai.statusDefault": "Nowcasting",
    "ai.mapAlt": "Flood depth map predicted by the Mini U-RNN for {city}",
    "ai.mapCaption": "Predicted water depth on the 128 x 128 grid",
    "ai.floodedArea": "Flooded area",
    "ai.totalRain": "Forcing rainfall",
    "ai.staticMaps": "Static maps",
    "ai.inference": "Inference",
    "ai.liveBadge": "live model",
    "ai.fallbackBadge": "contingency",
    "ai.fallbackNotice": "The Mini U-RNN could not run in this environment. The values below come from the local contingency file and are not model output.",
    "ai.legendTitle": "Depth (m)",
    "ai.operationalSignal": "Operational signal",
    "ai.confidence": "Operational confidence",
    "ai.depth": "Forecast depth",
    "ai.horizon": "Horizon",
    "ai.rain24h": "24 h rain",
    "ai.trend": "Trend",
    "mobile.title": "Mobile alert",
    "mobile.status": "Simulated interface",
    "summary.risk": "Risk signal",
    "summary.depth": "Depth",
    "summary.confidence": "Model confidence",
    "summary.rain1h": "1 h rain",
    "summary.river": "Water level",
    "summary.sensors": "Online sensors",
    "summary.signal": "Avg RSSI",
    "summary.horizon": "Horizon",
    "summary.aria": "Operational indicators",
    "alert.title": "Active alert",
    "alert.waiting": "Waiting for selection",
    "alert.event": "Possible urban flood",
    "alert.capSeverity": "CAP severity",
    "alert.urgency": "Urgency",
    "alert.certainty": "Certainty",
    "alert.start": "Start",
    "alert.expires": "Expires",
    "alert.action": "Action",
    "alert.area": "Area",
    "alert.validity": "Validity",
    "alert.telegramSend": "Send Telegram",
    "alert.telegramSending": "Sending alert through Telegram...",
    "alert.telegramSent": "Alert sent through Telegram.",
    "alert.telegramError": "Failed to send through Telegram.",
    "pipeline.title": "Pipeline",
    "pipeline.subtitle": "Input to alert",
    "pipeline.input": "Input",
    "pipeline.validation": "Validation",
    "pipeline.enrichment": "Enrichment",
    "pipeline.classification": "Classification",
    "pipeline.alert": "Alert",
    "evidence.title": "Evidence and data origin",
    "evidence.subtitle": "Simulation, local cache and modeled official sources",
    "origin.panel": "Data origin summary",
    "table.source": "Source",
    "table.indicator": "Indicator",
    "table.value": "Value",
    "table.risk": "Risk",
    "table.origin": "Origin",
    "table.detail": "Detail",
    "assistant.widget": "Climate assistant",
    "assistant.button": "Climate AI",
    "assistant.kicker": "Gemini connected to the dashboard",
    "assistant.title": "Climate assistant",
    "assistant.close": "Close assistant",
    "assistant.context": "Current municipality: {city} · {risk} · {minutes} min",
    "assistant.welcome": "I am the TechGuard Climate AI assistant. I can explain the selected municipality risk, data origins, Sentinel-2 indices and the nowcasting produced by the Mini U-RNN.",
    "assistant.loading": "Analyzing evidence, sources and dashboard data...",
    "assistant.suggestions": "Quick questions",
    "assistant.suggestion.risk": "Current risk",
    "assistant.suggestion.sources": "Sources and origin",
    "assistant.suggestion.indices": "Sentinel indices",
    "assistant.question.risk": "Explain the current risk for {cidade}.",
    "assistant.question.sources": "Which data is simulated and which sources feed the application?",
    "assistant.question.indices": "How should RGB, NDVI, NDWI, MNDWI and NDBI be interpreted in this dashboard?",
    "assistant.placeholder": "Ask about risk, sources or indices...",
    "assistant.inputLabel": "Message for the assistant",
    "assistant.send": "Send",
    "error.state": "Failed to load application state.",
    "error.chat": "Failed to query the assistant."
  }
};

let appState = null;
let selectedSlug = "blumenau";
let selectedMapMode = "rgb";
let resizeTimer = null;
let assistantInitialized = false;
let assistantWelcomeShown = false;
let assistantMessages = [];
let assistantBusy = false;
let telegramBusy = false;
let currentLanguage = localStorage.getItem(languageStorageKey) === "en" ? "en" : "pt";

const formatNumber = (value, suffix = "") => {
  if (value === null || value === undefined) return currentLanguage === "en" ? "n/a" : "n/d";
  if (typeof value === "number") {
    const text = Number.isInteger(value)
      ? String(value)
      : value.toLocaleString(languageMap[currentLanguage], { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    return `${text}${suffix}`;
  }
  return `${String(value)}${suffix}`;
};

// A profundidade prevista precisa de duas casas: os limiares de risco ficam em 0,05 m,
// 0,12 m e 0,25 m, e arredondar para uma casa esconderia de que lado do limiar o valor está.
const formatDepth = (value) => {
  if (typeof value !== "number") return formatNumber(value, " m");
  return `${value.toLocaleString(languageMap[currentLanguage], { minimumFractionDigits: 2, maximumFractionDigits: 2 })} m`;
};

const formatCount = (value) => Number(value).toLocaleString(languageMap[currentLanguage]);

const byId = (id) => document.getElementById(id);

const escapeHtml = (value) => String(value)
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll("\"", "&quot;")
  .replaceAll("'", "&#039;");

const languageMap = {
  pt: "pt-BR",
  en: "en-US"
};

const riskLabels = {
  en: {
    safe: "Safe",
    attention: "Attention",
    alert: "Alert",
    critical: "Critical"
  }
};

const originLabels = {
  en: {
    simulated: "Simulated",
    cached_official: "Official source in cache",
    derived_model: "Demonstration model",
    live_model: "Model running on the server"
  }
};

const sourceNames = {
  en: {
    sensores: "LoRa/Meshtastic Sensors",
    cemaden: "CEMADEN",
    ana: "ANA/HidroWeb",
    ibge: "IBGE",
    sgb: "SGB/CPRM",
    mapbiomas: "MapBiomas",
    nowcasting: "U-RNN nowcasting (ConvGRU)"
  }
};

const cityAreas = {
  en: {
    blumenau: "Ribeirão Fortaleza and Itajaí-Açu surroundings",
    joinville: "Rio Cachoeira, Bucarein and central area",
    florianopolis: "Itacorubi, Santa Mônica and urban drainage corridors"
  }
};

const trendLabels = {
  en: {
    "em elevação": "rising",
    "estável com chuva persistente": "stable with persistent rain",
    "em elevação lenta": "slowly rising"
  }
};

const capLabels = {
  pt: {
    Immediate: "Imediata",
    Expected: "Esperada",
    Likely: "Provável",
    Possible: "Possível",
    Extreme: "Extrema",
    Severe: "Severa",
    Moderate: "Moderada",
    Minor: "Baixa"
  },
  en: {
    Immediate: "Immediate",
    Expected: "Expected",
    Likely: "Likely",
    Possible: "Possible",
    Extreme: "Extreme",
    Severe: "Severe",
    Moderate: "Moderate",
    Minor: "Minor"
  }
};

const evidenceLabels = {
  en: {
    "Nível de água": "Water level",
    "Chuva acumulada": "Accumulated rain",
    "Taxa de subida": "Rise rate",
    "Umidade do solo": "Soil moisture",
    "Chuva observada em 1 hora": "Observed rain in 1 hour",
    "Nível do Rio Itajaí-Açu": "Itajaí-Açu River level",
    "Nível do Rio Cachoeira": "Cachoeira River level",
    "Nível do Canal do Itacorubi": "Itacorubi channel level",
    "Recorte municipal": "Municipal boundary",
    "Suscetibilidade oficial": "Official susceptibility",
    "Uso e cobertura do solo": "Land use and cover",
    "Profundidade prevista": "Forecast depth"
  }
};

const valueLabels = {
  en: {
    Alta: "High",
    Média: "Medium",
    Media: "Medium",
    "área urbanizada": "urbanized area"
  }
};

const indexTranslations = {
  en: {
    "Satélite": "Satellite",
    "Composição visual calculada com bandas Sentinel-2 B04, B03 e B02.": "Visual composition calculated with Sentinel-2 B04, B03 and B02 bands.",
    "Vigor de vegetação calculado com B08 e B04.": "Vegetation vigor calculated with B08 and B04.",
    "Água superficial calculada com B03 e B08.": "Surface water calculated with B03 and B08.",
    "Água em área urbanizada calculada com B03 e B11.": "Water in urban areas calculated with B03 and B11.",
    "Superfície construída calculada com B11 e B08.": "Built-up surface calculated with B11 and B08.",
    "RGB visual": "Visual RGB"
  }
};

const instructionTranslations = {
  en: {
    "Acionar resposta municipal, evitar deslocamentos na área e preparar evacuação preventiva.": "Activate municipal response, avoid travel in the area and prepare preventive evacuation.",
    "Mobilizar equipes de prontidão e orientar deslocamentos fora das áreas baixas.": "Mobilize standby teams and direct travel away from low-lying areas.",
    "Orientar equipes para vistoria de pontos de alagamento e vias críticas.": "Direct teams to inspect flood-prone points and critical roads.",
    "Acionar resposta municipal e evitar circulação em vias alagáveis.": "Activate municipal response and avoid circulation on flood-prone roads.",
    "Manter monitoramento de rotina.": "Maintain routine monitoring.",
    "Reforçar acompanhamento dos pluviômetros e equipes de campo.": "Increase monitoring of rain gauges and field teams.",
    "Preparar equipes, verificar rotas de evacuação e comunicar lideranças locais.": "Prepare teams, check evacuation routes and notify local leadership.",
    "Reforçar acompanhamento da chuva acumulada e pontos de alagamento.": "Increase monitoring of accumulated rain and flood points.",
    "Acompanhar pontos de drenagem e preparar comunicação preventiva.": "Monitor drainage points and prepare preventive communication.",
    "Acionar resposta municipal e restringir circulação em áreas de alagamento recorrente.": "Activate municipal response and restrict circulation in recurring flood areas."
  }
};

function t(key, values = {}) {
  const template = i18n[currentLanguage]?.[key] || i18n.pt[key] || key;
  return Object.entries(values).reduce(
    (text, [name, value]) => text.replaceAll(`{${name}}`, String(value)),
    template
  );
}

function setText(id, key, values = {}) {
  const element = byId(id);
  if (element) element.textContent = t(key, values);
}

function setAttribute(id, name, key, values = {}) {
  const element = byId(id);
  if (element) element.setAttribute(name, t(key, values));
}

function applyStaticTranslations() {
  document.title = t("document.title");
  document.documentElement.lang = languageMap[currentLanguage];
  setText("brand-title", "brand.title");
  setText("brand-subtitle", "brand.subtitle");
  setText("updated-label", "header.updated");
  setText("language-toggle-primary", "language.next");
  setText("language-toggle-secondary", "language.action");
  setAttribute("language-toggle", "aria-label", "language.aria");
  setText("overview-title", "overview.title");
  setText("overview-subtitle", "overview.subtitle");
  setAttribute("city-switcher", "aria-label", "city.selector");
  setText("map-title", "map.title");
  setAttribute("map-toolbar", "aria-label", "map.layers");
  setAttribute("map-canvas", "aria-label", "map.canvas");
  setText("ai-title", "ai.title");
  setText("mobile-title", "mobile.title");
  setText("mobile-status", "mobile.status");
  setAttribute("summary-grid", "aria-label", "summary.aria");
  setText("alert-title", "alert.title");
  setText("pipeline-title", "pipeline.title");
  setText("pipeline-subtitle", "pipeline.subtitle");
  setText("evidence-subtitle", "evidence.subtitle");
  setText("th-source", "table.source");
  setText("th-indicator", "table.indicator");
  setText("th-value", "table.value");
  setText("th-risk", "table.risk");
  setText("th-origin", "table.origin");
  setText("th-detail", "table.detail");
  setText("assistant-kicker", "assistant.kicker");
  setText("assistant-title", "assistant.title");
  setText("suggest-risk", "assistant.suggestion.risk");
  setText("suggest-sources", "assistant.suggestion.sources");
  setText("suggest-indices", "assistant.suggestion.indices");
  setAttribute("assistant-widget", "aria-label", "assistant.widget");
  setAttribute("assistant-close", "aria-label", "assistant.close");
  setAttribute("assistant-input", "aria-label", "assistant.inputLabel");

  const evidenceTitle = document.querySelector(".evidence-section .section-title h2");
  if (evidenceTitle) evidenceTitle.textContent = t("evidence.title");

  const assistantToggleLabel = byId("assistant-toggle")?.querySelector("span:last-child");
  if (assistantToggleLabel) assistantToggleLabel.textContent = t("assistant.button");

  const suggestions = document.querySelector(".assistant-suggestions");
  if (suggestions) suggestions.setAttribute("aria-label", t("assistant.suggestions"));

  const input = byId("assistant-input");
  if (input) input.placeholder = t("assistant.placeholder");

  const submit = byId("assistant-form")?.querySelector("button");
  if (submit) submit.textContent = t("assistant.send");

  const originPanel = byId("origin-panel");
  if (originPanel) originPanel.setAttribute("aria-label", t("origin.panel"));
}

function localizeRisk(level, fallback) {
  return currentLanguage === "en" ? (riskLabels.en[level] || fallback) : fallback;
}

function localizeOrigin(type, fallback) {
  return currentLanguage === "en" ? (originLabels.en[type] || fallback) : fallback;
}

function localizeSource(sourceId, fallback) {
  return currentLanguage === "en" ? (sourceNames.en[sourceId] || fallback) : fallback;
}

function localizeArea(city) {
  return currentLanguage === "en" ? (cityAreas.en[city.slug] || city.scenario.area_label) : city.scenario.area_label;
}

function localizeTrend(value) {
  return currentLanguage === "en" ? (trendLabels.en[value] || value) : value;
}

function localizeCap(value) {
  return capLabels[currentLanguage]?.[value] || value;
}

function localizeEvidenceLabel(value) {
  return currentLanguage === "en" ? (evidenceLabels.en[value] || value) : value;
}

function localizeValue(value) {
  if (currentLanguage !== "en") return value;
  return String(valueLabels.en[value] || value)
    .replace(/(\d+),(\d+)/g, "$1.$2")
    .replace("área urbanizada", "urbanized area");
}

function localizeIndexValue(value) {
  return currentLanguage === "en" ? (indexTranslations.en[value] || value) : value;
}

function localizeInstruction(value) {
  return currentLanguage === "en" ? (instructionTranslations.en[value] || value) : value;
}

function localizedModeLabel(mode) {
  return localizeIndexValue(mode.label);
}

function localizedModeNote(mode) {
  return localizeIndexValue(mode.note);
}

function localizedModeFormula(mode) {
  return localizeIndexValue(mode.formula);
}

function localizedAlertDescription(city) {
  if (currentLanguage !== "en") return city.alert.description;
  const minimumRiskWeight = Math.max((riskOrder[city.risk_level] || 0) - 1, 1);
  const reasons = city.evidence
    .filter((item) => (riskOrder[item.risk_level] || 0) >= minimumRiskWeight)
    .slice(0, 3)
    .map((item) => `${localizeSource(item.source_id, item.source_name)}: ${localizeEvidenceLabel(item.label)} (${localizeValue(item.value)})`);
  const reasonText = reasons.length ? reasons.join("; ") : "no relevant operational anomaly in the monitored sources";
  return `TechGuard Climate AI identified ${localizeRisk(city.risk_level, city.risk_label).toLowerCase()} flood risk in ${localizeArea(city)}. Main evidence: ${reasonText}.`;
}

function localizedMobileMessage(city) {
  if (currentLanguage !== "en") return city.alert.mobile_message;
  return `${localizeRisk(city.alert.risk_level, city.alert.risk_label)} in ${city.name} - ${localizeArea(city)}. Horizon: ${city.alert.horizon_minutes} min. ${localizeInstruction(city.alert.instruction)}`;
}

function localizedPipelineStep(city, step, index) {
  if (currentLanguage !== "en") return step;
  const sourceNamesText = [...new Set(city.evidence.map((item) => localizeSource(item.source_id, item.source_name)))].join(", ");
  const sensorCount = city.sensors?.length || 0;
  const steps = [
    {
      title: t("pipeline.input"),
      description: `${sensorCount} environmental reading(s) received for ${city.monitoring_point.name}.`
    },
    {
      title: t("pipeline.validation"),
      description: "JSON payloads checked for required fields, coordinates, ISO 8601 timestamps and numeric values."
    },
    {
      title: t("pipeline.enrichment"),
      description: `${new Set(city.evidence.map((item) => item.source_id)).size} combined sources: ${sourceNamesText}.`
    },
    {
      title: t("pipeline.classification"),
      description: `Final risk defined as ${localizeRisk(city.risk_level, city.risk_label)} by conservative evidence aggregation.`
    },
    {
      title: t("pipeline.alert"),
      description: "CAP-inspired message generated for the municipal dashboard and simulated mobile interface."
    }
  ];
  return steps[index] || step;
}

function localizedEvidenceDetail(item, city) {
  if (currentLanguage !== "en") return item.detail;
  const cache = city.official_cache;
  switch (item.source_id) {
    case "sensores":
      return `${localizeRisk(item.risk_level, item.risk_label)} simulated reading from ${city.monitoring_point.name}; generated in local JSONL for the software-only demonstration.`;
    case "cemaden":
      return `24-hour accumulation: ${formatNumber(cache.cemaden.rain_24h_mm, " mm")} at station ${cache.cemaden.station_name}.`;
    case "ana":
      return `${cache.ana.river_name} trend: ${localizeTrend(cache.ana.trend)} at station ${cache.ana.station_name}.`;
    case "ibge":
      return `Alert associated with the municipal boundary of ${city.name} (${cache.ibge.municipality_code}).`;
    case "sgb":
      return `Official susceptibility class stored locally for the POC: ${localizeValue(cache.sgb.dominant_class)}.`;
    case "mapbiomas":
      return `Vegetation: ${formatNumber(cache.mapbiomas.vegetation_percent, "%")}. Water: ${formatNumber(cache.mapbiomas.water_percent, "%")}.`;
    case "nowcasting": {
      const nowcasting = city.nowcasting;
      if (!nowcasting.is_live_model) {
        return `Mini U-RNN unavailable in this environment: ${nowcasting.unavailable_reason || "reason not reported"}`;
      }
      return `${nowcasting.model.rollout_steps} steps of ${nowcasting.forcing.step_minutes} min forced by `
        + `${formatNumber(nowcasting.forcing.total_rain_mm)} mm of rainfall, in ${formatNumber(nowcasting.model.inference_ms)} ms. `
        + `Flooded area: ${formatNumber(nowcasting.flooded_area_percent, "%")}. `
        + `Maps: ${nowcasting.static_maps.uses_local_rasters ? "municipal DEM and HAND" : "UrbanFlood24 proxy catchment"}.`;
    }
    default:
      return item.detail;
  }
}

function localizedOriginDetail(type, fallback) {
  if (currentLanguage !== "en") return fallback;
  return {
    simulated: "Local JSONL reading generated for software-only demonstration.",
    cached_official: "Local sample modeled from official sources/cache; not queried in real time.",
    derived_model: "Local simplified nowcasting output; not an operational real-time forecast.",
    live_model: "Recurrent convolutional network loaded in PyTorch and run live on CPU for every request. Not a hydraulic model calibrated for this municipality."
  }[type] || fallback;
}

async function loadState() {
  const response = await fetch("/api/state");
  if (!response.ok) throw new Error(t("error.state"));
  appState = await response.json();
  render();
}

function render() {
  const selected = getSelectedMunicipality();
  applyStaticTranslations();
  byId("global-status").textContent = t("status.globalRisk", {
    risk: localizeRisk(appState.summary.global_risk, appState.summary.global_risk_label)
  });
  byId("global-status").style.borderColor = riskColors[appState.summary.global_risk];
  byId("updated-at").textContent = formatDate(appState.generated_at);
  renderDataDisclosure();
  renderCitySwitcher();
  renderSummary(selected);
  renderAIInsight(selected);
  renderMap(selected);
  renderMobile(selected);
  renderAlert(selected);
  renderPipeline(selected);
  renderEvidence(selected);
  renderAssistantContext(selected);
}

function getSelectedMunicipality() {
  return appState.municipalities.find((item) => item.slug === selectedSlug) || appState.municipalities[0];
}

function renderDataDisclosure() {
  const status = appState.nowcasting_status || {};
  const modelCard = status.available
    ? `
    <div class="source-card source-card-model">
      <strong>${escapeHtml(t("data.model.label"))}</strong>
      <p>${escapeHtml(t("data.model.description"))}</p>
    </div>
  `
    : `
    <div class="source-card source-card-demo">
      <strong>${escapeHtml(t("data.model.unavailable"))}</strong>
      <p>${escapeHtml(status.reason || t("ai.fallbackNotice"))}</p>
    </div>
  `;

  byId("data-disclosure").innerHTML = `
    <div class="source-card source-card-demo">
      <strong>${escapeHtml(t("data.demo.label"))}</strong>
      <p>${escapeHtml(t("data.demo.description"))}</p>
    </div>
    ${modelCard}
    <div class="source-card source-card-live">
      <strong>${escapeHtml(t("data.sentinel.label"))}</strong>
      <p>${escapeHtml(t("data.sentinel.description"))}</p>
    </div>
  `;
}

function renderCitySwitcher() {
  const container = byId("city-switcher");
  container.innerHTML = appState.municipalities.map((city) => `
    <button class="city-button ${city.slug === selectedSlug ? "is-active" : ""}"
      style="--risk-color: ${riskColors[city.risk_level]}"
      data-slug="${city.slug}">
      <span class="city-topline">
        <span class="city-name">${escapeHtml(city.name)}</span>
        <span class="city-risk-badge" style="background:${riskColors[city.risk_level]}">${escapeHtml(localizeRisk(city.risk_level, city.risk_label))}</span>
      </span>
      <span class="city-risk">${escapeHtml(localizeArea(city))}</span>
      <span class="city-metrics">
        <span><strong>${formatNumber(city.kpis.rain_1h_mm)}</strong> mm 1h</span>
        <span><strong>${formatDepth(city.nowcasting.max_depth_m)}</strong> U-RNN</span>
      </span>
    </button>
  `).join("");

  container.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      selectedSlug = button.dataset.slug;
      render();
    });
  });
}

function renderSummary(city) {
  const kpis = city.kpis;
  const nowcasting = city.nowcasting;
  const metrics = [
    { key: "risk", label: t("summary.risk"), value: localizeRisk(city.risk_level, city.risk_label) },
    { key: "depth", label: t("summary.depth"), value: formatDepth(nowcasting.max_depth_m) },
    { key: "confidence", label: t("summary.confidence"), value: formatNumber(nowcasting.confidence_percent, "%") },
    { key: "rain1h", label: t("summary.rain1h"), value: formatNumber(kpis.rain_1h_mm, " mm") },
    { key: "river", label: t("summary.river"), value: formatNumber(kpis.river_level_m, " m") },
    { key: "sensors", label: t("summary.sensors"), value: kpis.online_sensors },
    { key: "signal", label: t("summary.signal"), value: formatNumber(kpis.rssi_avg_dbm, " dBm") },
    { key: "horizon", label: t("summary.horizon"), value: `${kpis.horizon_minutes} min` }
  ];

  byId("summary-grid").innerHTML = metrics.map((metric) => `
    <div class="metric metric-${metric.key}">
      <strong>${escapeHtml(metric.value)}</strong>
      <span>${escapeHtml(metric.label)}</span>
    </div>
  `).join("");
}

function renderAIInsight(city) {
  const nowcasting = city.nowcasting;
  const cache = city.official_cache;
  const live = Boolean(nowcasting.is_live_model);
  const confidence = Math.max(0, Math.min(100, Number(nowcasting.confidence_percent) || 0));
  const badge = live ? t("ai.liveBadge") : t("ai.fallbackBadge");
  byId("ai-status").textContent = `${city.name} · ${badge}`;

  const notice = live ? "" : `
    <p class="ai-fallback-notice">${escapeHtml(t("ai.fallbackNotice"))}</p>
  `;

  const detail = live ? `
    <div><span>${escapeHtml(t("ai.floodedArea"))}</span><strong>${formatNumber(nowcasting.flooded_area_percent, "%")}</strong></div>
    <div><span>${escapeHtml(t("ai.totalRain"))}</span><strong>${formatNumber(nowcasting.forcing.total_rain_mm, " mm")}</strong></div>
  ` : `
    <div><span>${escapeHtml(t("ai.rain24h"))}</span><strong>${formatNumber(cache.cemaden.rain_24h_mm, " mm")}</strong></div>
    <div><span>${escapeHtml(t("ai.trend"))}</span><strong>${escapeHtml(localizeTrend(cache.ana.trend))}</strong></div>
  `;

  byId("ai-panel").innerHTML = `
    ${notice}
    ${live ? renderNowcastMap(city, nowcasting) : ""}
    <div class="ai-score">
      <span>${escapeHtml(t("ai.operationalSignal"))}</span>
      <strong>${escapeHtml(localizeRisk(city.risk_level, city.risk_label))}</strong>
    </div>
    <div class="confidence-block">
      <div>
        <span>${escapeHtml(t("ai.confidence"))}</span>
        <strong>${formatNumber(confidence, "%")}</strong>
      </div>
      <div class="confidence-track" aria-hidden="true">
        <span style="width:${confidence}%"></span>
      </div>
    </div>
    <div class="ai-grid">
      <div><span>${escapeHtml(t("ai.depth"))}</span><strong>${formatDepth(nowcasting.max_depth_m)}</strong></div>
      <div><span>${escapeHtml(t("ai.horizon"))}</span><strong>${nowcasting.horizon_minutes} min</strong></div>
      ${detail}
    </div>
    ${live ? renderModelBadge(nowcasting) : ""}
  `;
}

function renderNowcastMap(city, nowcasting) {
  const source = `/api/nowcasting-image?municipio=${encodeURIComponent(city.slug)}&width=512&height=512`;
  const legend = [
    { color: "#badef0", label: "0,05" },
    { color: "#62b3de", label: "0,12" },
    { color: "#256ebd", label: "0,25" },
    { color: "#1a3e94", label: "0,50" }
  ];
  return `
    <figure class="nowcast-map">
      <img src="${source}" alt="${escapeHtml(t("ai.mapAlt", { city: city.name }))}" loading="lazy">
      <figcaption>
        <span>${escapeHtml(t("ai.mapCaption"))}</span>
        <span class="nowcast-legend" aria-label="${escapeHtml(t("ai.legendTitle"))}">
          ${legend.map((item) => `
            <span><i style="background:${item.color}"></i>${item.label}</span>
          `).join("")}
        </span>
      </figcaption>
    </figure>
  `;
}

function renderModelBadge(nowcasting) {
  const model = nowcasting.model;
  const staticMaps = nowcasting.static_maps;
  const origin = currentLanguage === "en"
    ? (staticMaps.uses_local_rasters ? "Municipal DEM and HAND" : "UrbanFlood24 proxy catchment")
    : staticMaps.origin_label;
  return `
    <div class="model-stack">
      <span>${escapeHtml(model.name)}</span>
      <span>ConvGRU</span>
      <span>${formatCount(model.parameters)} ${currentLanguage === "en" ? "params" : "parâmetros"}</span>
      <span>${escapeHtml(t("ai.inference"))}: ${formatNumber(model.inference_ms)} ms</span>
    </div>
    <p class="model-origin">${escapeHtml(t("ai.staticMaps"))}: ${escapeHtml(origin)}</p>
  `;
}

function renderMap(city) {
  const canvas = byId("map-canvas");
  const provider = appState.evidence.spectral_source?.provider || "Earth Search";
  const mode = getMapMode();
  canvas.innerHTML = "";
  canvas.className = `map-canvas map-mode-${mode.id}`;
  canvas.setAttribute("aria-label", t("map.canvas"));
  byId("map-caption").textContent = `${city.name} · ${localizedModeLabel(mode)}`;
  renderMapToolbar();

  const image = document.createElement("img");
  image.className = "spectral-image";
  image.alt = t("map.imageAlt", { mode: localizedModeLabel(mode), city: city.name });
  image.src = spectralImageUrl(city, mode, canvas);
  image.addEventListener("load", () => image.classList.add("is-loaded"));
  image.addEventListener("error", () => {
    canvas.querySelector(".map-empty")?.remove();
    const empty = document.createElement("div");
    empty.className = "map-empty";
    empty.textContent = t("map.error");
    canvas.appendChild(empty);
  });
  canvas.appendChild(image);

  if (mode.id !== "rgb") {
    const legend = document.createElement("div");
    legend.className = "index-legend";
    legend.innerHTML = `
      <strong>${escapeHtml(mode.short_label)}</strong>
      <span>${escapeHtml(t("map.indexLegend"))}</span>
    `;
    canvas.appendChild(legend);
  }

  const marker = document.createElement("div");
  marker.className = "selected-map-marker";
  marker.style.borderColor = riskColors[city.risk_level];
  marker.innerHTML = `
    <strong>${escapeHtml(city.name)}</strong>
    <span>${escapeHtml(localizeArea(city))}</span>
  `;
  canvas.appendChild(marker);

  const info = document.createElement("div");
  info.className = "map-info";
  info.innerHTML = `
    <div>
      <span>${escapeHtml(localizeRisk(city.risk_level, city.risk_label))}</span>
      <span>${escapeHtml(mode.short_label)}</span>
    </div>
    <p>${escapeHtml(`${localizedModeFormula(mode)}. ${localizedModeNote(mode)}`)}</p>
    <small class="scene-status">${escapeHtml(t("map.loadingScene"))}</small>
  `;
  canvas.appendChild(info);
  renderSceneStatus(city, mode, info.querySelector(".scene-status"));

  const attribution = document.createElement("div");
  attribution.className = "map-attribution";
  attribution.textContent = t("map.attribution", { provider });
  canvas.appendChild(attribution);
}

function getMapMode() {
  const modes = appState.evidence.spectral_indices || [];
  return modes.find((mode) => mode.id === selectedMapMode) || modes[0] || {
    id: "rgb",
    label: currentLanguage === "en" ? "Satellite" : "Satélite",
    short_label: "RGB",
    formula: currentLanguage === "en" ? "Visual RGB" : "RGB visual",
    note: currentLanguage === "en" ? "Visual image from the tile provider." : "Imagem visual do provedor de tiles."
  };
}

function renderMapToolbar() {
  const container = byId("map-toolbar");
  const modes = appState.evidence.spectral_indices || [];
  container.innerHTML = modes.map((mode) => `
    <button class="map-layer-button ${mode.id === selectedMapMode ? "is-active" : ""}"
      type="button"
      data-mode="${escapeHtml(mode.id)}"
      title="${escapeHtml(localizedModeNote(mode))}">
      ${escapeHtml(mode.short_label)}
    </button>
  `).join("");

  container.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      selectedMapMode = button.dataset.mode;
      renderMap(getSelectedMunicipality());
    });
  });
}

function spectralImageUrl(city, mode, canvas) {
  const width = Math.round(canvas.clientWidth || 960);
  const height = Math.round(canvas.clientHeight || 540);
  const params = new URLSearchParams({
    municipio: city.slug,
    modo: mode.id,
    width: String(width),
    height: String(height),
    selection: spectralImageCacheKey
  });
  return `/api/spectral-image?${params.toString()}`;
}

async function renderSceneStatus(city, mode, element) {
  if (!element) return;
  const currentSlug = city.slug;
  const currentMode = mode.id;
  try {
    const response = await fetch(`/api/spectral-scene?municipio=${encodeURIComponent(city.slug)}`);
    if (!response.ok) throw new Error(t("map.sceneUnavailable"));
    const payload = await response.json();
    if (selectedSlug !== currentSlug || selectedMapMode !== currentMode) return;
    const scene = payload.scene;
    const localCloud = scene.local_cloud_cover === null || scene.local_cloud_cover === undefined
      ? null
      : formatNumber(scene.local_cloud_cover, "%");
    const sceneCloud = scene.cloud_cover === null || scene.cloud_cover === undefined
      ? formatNumber(null)
      : formatNumber(scene.cloud_cover, "%");
    const cloudText = localCloud
      ? t("map.localCloud", { cloud: localCloud })
      : t("map.sceneCloud", { cloud: sceneCloud });
    const selection = scene.selection_strategy === "clearest_recent"
      ? t("selection.clearestRecent")
      : t("selection.latest");
    element.textContent = `${selection} ${formatDate(scene.datetime)} · ${cloudText} · ${scene.item_id}`;
  } catch (error) {
    if (selectedSlug === currentSlug && selectedMapMode === currentMode) {
      element.textContent = t("map.sceneUnavailable");
    }
  }
}

function renderMobile(city) {
  const alert = city.alert;
  byId("phone-alert").innerHTML = `
    <span class="risk-badge" style="background:${riskColors[alert.risk_level]}">${escapeHtml(localizeRisk(alert.risk_level, alert.risk_label))}</span>
    <p class="alert-copy">${escapeHtml(localizedMobileMessage(city))}</p>
    <div class="alert-grid">
      <div><strong>${escapeHtml(t("alert.area"))}</strong><span>${escapeHtml(localizeArea(city))}</span></div>
      <div><strong>${escapeHtml(t("summary.horizon"))}</strong><span>${alert.horizon_minutes} min</span></div>
      <div><strong>${escapeHtml(t("alert.validity"))}</strong><span>${formatDate(alert.expires)}</span></div>
    </div>
    <div class="alert-actions mobile-alert-actions">
      <button class="telegram-send" data-telegram-send type="button">${escapeHtml(t("alert.telegramSend"))}</button>
      <span class="telegram-status" data-telegram-status role="status" aria-live="polite"></span>
    </div>
  `;

  bindTelegramButtons(city);
}

function renderAlert(city) {
  const alert = city.alert;
  byId("alert-meta").textContent = `${alert.identifier} · ${t("alert.event")}`;
  byId("alert-detail").innerHTML = `
    <span class="risk-badge" style="background:${riskColors[alert.risk_level]}">${escapeHtml(localizeRisk(alert.risk_level, alert.risk_label))}</span>
    <p class="alert-copy">${escapeHtml(localizedAlertDescription(city))}</p>
    <div class="alert-grid">
      <div><strong>${escapeHtml(t("alert.capSeverity"))}</strong><span>${escapeHtml(localizeCap(alert.severity))}</span></div>
      <div><strong>${escapeHtml(t("alert.urgency"))}</strong><span>${escapeHtml(localizeCap(alert.urgency))}</span></div>
      <div><strong>${escapeHtml(t("alert.certainty"))}</strong><span>${escapeHtml(localizeCap(alert.certainty))}</span></div>
      <div><strong>${escapeHtml(t("alert.start"))}</strong><span>${formatDate(alert.effective)}</span></div>
      <div><strong>${escapeHtml(t("alert.expires"))}</strong><span>${formatDate(alert.expires)}</span></div>
      <div><strong>${escapeHtml(t("alert.action"))}</strong><span>${escapeHtml(localizeInstruction(alert.instruction))}</span></div>
    </div>
    <div class="alert-actions">
      <button class="telegram-send" data-telegram-send type="button">${escapeHtml(t("alert.telegramSend"))}</button>
      <span class="telegram-status" data-telegram-status role="status" aria-live="polite"></span>
    </div>
  `;

  bindTelegramButtons(city);
}

async function sendTelegramAlert(city) {
  if (telegramBusy) return;
  telegramBusy = true;
  const buttons = document.querySelectorAll("[data-telegram-send]");
  const statuses = document.querySelectorAll("[data-telegram-status]");
  buttons.forEach((button) => { button.disabled = true; });
  statuses.forEach((status) => {
    status.className = "telegram-status";
    status.textContent = t("alert.telegramSending");
  });

  try {
    const response = await fetch("/api/telegram/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        municipality: city.slug,
        language: currentLanguage
      })
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || t("alert.telegramError"));
    statuses.forEach((status) => {
      status.className = "telegram-status is-success";
      status.textContent = t("alert.telegramSent");
    });
  } catch (error) {
    statuses.forEach((status) => {
      status.className = "telegram-status is-error";
      status.textContent = error.message || t("alert.telegramError");
    });
  } finally {
    telegramBusy = false;
    buttons.forEach((button) => { button.disabled = false; });
  }
}

function bindTelegramButtons(city) {
  document.querySelectorAll("[data-telegram-send]").forEach((button) => {
    button.onclick = () => sendTelegramAlert(city);
  });
}

function renderPipeline(city) {
  byId("pipeline-list").innerHTML = city.pipeline_steps.map((step, index) => localizedPipelineStep(city, step, index)).map((step) => `
    <li>
      <strong>${escapeHtml(step.title)}</strong>
      <p>${escapeHtml(step.description)}</p>
    </li>
  `).join("");
}

function renderEvidence(city) {
  const rows = [...city.evidence].sort((a, b) => riskOrder[b.risk_level] - riskOrder[a.risk_level]);
  byId("evidence-table").innerHTML = rows.map((item) => `
    <tr>
      <td>${escapeHtml(localizeSource(item.source_id, item.source_name))}</td>
      <td>${escapeHtml(localizeEvidenceLabel(item.label))}</td>
      <td>${escapeHtml(localizeValue(item.value))}</td>
      <td><span class="risk-badge" style="background:${riskColors[item.risk_level]}">${escapeHtml(localizeRisk(item.risk_level, item.risk_label))}</span></td>
      <td><span class="origin-badge origin-${escapeHtml(item.origin_type)}">${escapeHtml(localizeOrigin(item.origin_type, item.origin_label))}</span></td>
      <td>${escapeHtml(localizedEvidenceDetail(item, city))}</td>
    </tr>
  `).join("");

  renderOriginPanel(city, rows);
}

function renderOriginPanel(city, rows) {
  const originGroups = rows.reduce((groups, item) => {
    const key = item.origin_type;
    if (!groups[key]) {
      groups[key] = {
        count: 0,
        label: localizeOrigin(item.origin_type, item.origin_label),
        detail: localizedOriginDetail(item.origin_type, item.origin_detail),
        type: item.origin_type
      };
    }
    groups[key].count += 1;
    return groups;
  }, {});

  byId("origin-panel").innerHTML = `
    <h3>${escapeHtml(city.name)}</h3>
    <p>${escapeHtml(t("data.demo.description"))}</p>
    <dl>
      ${Object.values(originGroups).map((group) => `
        <div>
          <dt><span class="origin-badge origin-${escapeHtml(group.type)}">${escapeHtml(group.label)}</span> ${group.count}</dt>
          <dd>${escapeHtml(group.detail)}</dd>
        </div>
      `).join("")}
    </dl>
  `;
}

function formatDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(languageMap[currentLanguage], {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  }).format(date);
}

function initLanguageToggle() {
  const toggle = byId("language-toggle");
  if (!toggle) return;
  toggle.addEventListener("click", () => {
    currentLanguage = currentLanguage === "pt" ? "en" : "pt";
    localStorage.setItem(languageStorageKey, currentLanguage);
    if (appState) {
      render();
    } else {
      applyStaticTranslations();
    }
  });
  applyStaticTranslations();
}

function initAssistant() {
  if (assistantInitialized) return;
  assistantInitialized = true;

  byId("assistant-toggle").addEventListener("click", () => setAssistantOpen(true));
  byId("assistant-close").addEventListener("click", () => setAssistantOpen(false));
  byId("assistant-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const input = byId("assistant-input");
    const message = input.value.trim();
    if (!message) return;
    input.value = "";
    sendAssistantMessage(message);
  });

  document.querySelectorAll(".assistant-suggestions button").forEach((button) => {
    button.addEventListener("click", () => {
      if (!appState) return;
      const city = getSelectedMunicipality();
      const question = t(button.dataset.questionKey, { cidade: city.name });
      setAssistantOpen(true);
      sendAssistantMessage(question);
    });
  });
}

function setAssistantOpen(open) {
  const widget = byId("assistant-widget");
  const toggle = byId("assistant-toggle");
  widget.classList.toggle("is-open", open);
  toggle.setAttribute("aria-expanded", String(open));
  if (open && !assistantWelcomeShown) {
    assistantWelcomeShown = true;
    appendAssistantMessage("assistant", t("assistant.welcome"));
  }
  if (open) byId("assistant-input").focus();
}

function renderAssistantContext(city) {
  const context = byId("assistant-context");
  if (!context) return;
  context.textContent = t("assistant.context", {
    city: city.name,
    risk: localizeRisk(city.risk_level, city.risk_label),
    minutes: city.kpis.horizon_minutes
  });
}

async function sendAssistantMessage(message) {
  if (assistantBusy || !appState) return;
  assistantBusy = true;
  const history = assistantMessages.slice(-8);
  appendAssistantMessage("user", message);
  assistantMessages.push({ role: "user", text: message });
  const pending = appendAssistantMessage("assistant", t("assistant.loading"), true);
  setAssistantControls(false);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        municipality: selectedSlug,
        history,
        language: currentLanguage
      })
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || t("error.chat"));
    updateAssistantMessage(pending, payload.reply);
    assistantMessages.push({ role: "assistant", text: payload.reply });
  } catch (error) {
    updateAssistantMessage(pending, error.message || t("error.chat"));
  } finally {
    assistantBusy = false;
    setAssistantControls(true);
  }
}

function appendAssistantMessage(role, text, loading = false) {
  const container = byId("assistant-messages");
  const message = document.createElement("div");
  message.className = `assistant-message assistant-message-${role}${loading ? " is-loading" : ""}`;
  message.innerHTML = formatAssistantText(text);
  container.appendChild(message);
  container.scrollTop = container.scrollHeight;
  return message;
}

function updateAssistantMessage(element, text) {
  element.classList.remove("is-loading");
  element.innerHTML = formatAssistantText(text);
  byId("assistant-messages").scrollTop = byId("assistant-messages").scrollHeight;
}

function formatAssistantText(text) {
  return escapeHtml(text)
    .replace(/\* /g, "\n- ")
    .replace(/([.!?])\s*-\s/g, "$1\n- ")
    .replace(/\n{2,}/g, "<br><br>")
    .replace(/\n/g, "<br>");
}

function setAssistantControls(enabled) {
  byId("assistant-input").disabled = !enabled;
  byId("assistant-form").querySelector("button").disabled = !enabled;
}

initLanguageToggle();
initAssistant();

loadState().catch((error) => {
  applyStaticTranslations();
  byId("global-status").textContent = error.message || t("error.state");
  byId("updated-at").textContent = t("header.pending");
});

window.addEventListener("resize", () => {
  if (!appState) return;
  window.clearTimeout(resizeTimer);
  resizeTimer = window.setTimeout(() => renderMap(getSelectedMunicipality()), 150);
});
