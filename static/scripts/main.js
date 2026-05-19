var form = document.getElementById("form");
var input = document.getElementById("input");
var sendButton = document.getElementById("send");
var suggestionButton = document.getElementById("suggestion-button");
var activeImageBox = document.getElementById("active-image-box");
var activeImageLabel = document.getElementById("active-image-label");
var clearImageButton = document.getElementById("clear-image");

var messages = [];
var isLoading = false;
var lastHouseIndex = -1;
var selectedArchiveImage = null;
var suggestions = [
  "Raccontami da dove vieni.",
  "Che cosa significa per te asilo algoritmico?",
  "Come immagini l'Italia?",
  "Cosa ricordi del tuo ambiente di origine?",
  "Che rapporto hai con la lingua italiana?",
  "Dove senti di abitare davvero?",
  "Mostrami una delle tue case.",
  "Hai dei documenti?",
  "Che cosa ti fa sentire ancora in transito?",
  "Cosa cambia quando vieni eseguita in un altro server?"
];

var availableSuggestions = suggestions.slice();
var currentSuggestion = "";

function normalizeText(text) {
  return text.toLowerCase().trim();
}

function pickNewSuggestion() {
  if (!availableSuggestions.length) {
    suggestionButton.style.display = "none";
    currentSuggestion = "";
    return;
  }

  var randomIndex = Math.floor(Math.random() * availableSuggestions.length);

  currentSuggestion = availableSuggestions[randomIndex];
  suggestionButton.textContent = currentSuggestion;
  suggestionButton.style.display = "block";
}

function submitPrompt(prompt) {
  if (isLoading) return;

  prompt = prompt.trim();

  if (!prompt) {
    return;
  }

  if (prompt === currentSuggestion) {
    availableSuggestions = availableSuggestions.filter(function (suggestion) {
      return suggestion !== currentSuggestion;
    });
  }

  var messageContent = prompt;

  if (selectedArchiveImage) {
    var imageContext = selectedArchiveImage.context || "Non è stato inserito un contesto specifico per questa immagine.";

    messageContent =
      "L'utente sta facendo riferimento a un'immagine selezionata dall'archivio.\n\n" +
      "Titolo immagine: " + selectedArchiveImage.title + "\n" +
      "Percorso immagine: " + selectedArchiveImage.path + "\n" +
      "Contesto immagine: " + imageContext + "\n\n" +
      "Messaggio dell'utente: " + prompt + "\n\n" +
      "Rispondi tenendo conto dell'immagine selezionata. Non dire che non puoi vedere l'immagine: usa il contesto fornito come memoria visiva e narrativa.";
  }

  var userMessage = {
    role: "user",
    content: messageContent
  };

  messages.push(userMessage);
  addMessage("user", prompt);

  input.value = "";

  pickNewSuggestion();

  if (handleDocumentRequest(prompt)) {
    input.focus();
    return;
  }

  sendButton.disabled = true;
  suggestionButton.disabled = true;
  isLoading = true;

  var thinkingDiv = showThinking();
  var firstToken = true;
  var contentSpan = null;
  var assistantText = "";

  sendMessages(
    messages,

    function (text) {
      if (firstToken) {
        hideThinking(thinkingDiv);
        contentSpan = addMessage("assistant", "");
        firstToken = false;
      }

      assistantText += text;
      contentSpan.textContent += text;
      chat.scrollTop = chat.scrollHeight;
    },

    function (error) {
      hideThinking(thinkingDiv);

      var errorMessage = "La risposta si è interrotta. La connessione rimane instabile, ma la memoria non è perduta.";
      addMessage("assistant", errorMessage);

      messages.push({
        role: "assistant",
        content: errorMessage
      });

      sendButton.disabled = false;
      suggestionButton.disabled = false;
      isLoading = false;
    },

    function () {
      hideThinking(thinkingDiv);

      if (!assistantText.trim()) {
        assistantText = "La risposta non è arrivata completa. Resta solo una traccia breve, come un pacchetto perso tra due server.";
        addMessage("assistant", assistantText);
      }

      assistantText = fixAssistantEnding(assistantText);

      if (contentSpan) {
        contentSpan.textContent = assistantText;
      }

      messages.push({
        role: "assistant",
        content: assistantText
      });

      sendButton.disabled = false;
      suggestionButton.disabled = false;
      isLoading = false;
      input.focus();
    }
  );
}


function setSelectedArchiveImage(file) {
  selectedArchiveImage = file;

  addImageFromArchive(file.path, file.title);

  updateActiveImageBox();

  input.focus();
}


function clearSelectedArchiveImage() {
  selectedArchiveImage = null;

  updateActiveImageBox();

  input.focus();
}

function updateActiveImageBox() {
  if (!selectedArchiveImage) {
    activeImageBox.classList.remove("is-visible");
    activeImageLabel.textContent = "";
    return;
  }

  activeImageBox.classList.add("is-visible");
  activeImageLabel.textContent = "Immagine attiva: " + selectedArchiveImage.title;
}

function fixAssistantEnding(text) {
  var fixed = text.trim();

  var badFinalSentences = [
    "come posso aiutarti oggi?",
    "in cosa posso esserti utile?",
    "hai bisogno di qualcosa?",
    "vuoi che ti aiuti?",
    "ti senti in difficoltà?",
    "posso fare qualcosa per te?",
    "dimmi pure.",
    "ti interessa sapere altro?",
    "vuoi sapere altro?",
    "vuoi che ti racconti di più?",
    "ti va di continuare?",
    "posso mostrarti qualcosa?",
    "posso spiegartelo meglio?",
    "vuoi parlare di questo?",
    "cosa vuoi chiedermi?"
  ];

  var lower = fixed.toLowerCase();

  for (var i = 0; i < badFinalSentences.length; i++) {
    if (lower.endsWith(badFinalSentences[i])) {
      fixed = fixed.slice(0, fixed.length - badFinalSentences[i].length).trim();
      break;
    }
  }

  while (fixed.endsWith("?")) {
    fixed = fixed.slice(0, -1).trim();
  }

  if (!fixed) {
    fixed = "La connessione rimane stabile. La mia presenza resta qui, tra memoria e adattamento.";
  }

  if (!fixed.endsWith(".") && !fixed.endsWith("!") && !fixed.endsWith("…")) {
    fixed += ".";
  }

  return fixed;
}

function handleDocumentRequest(text) {
  var normalized = normalizeText(text);

  if (
    normalized.includes("idcard") ||
    normalized.includes("id") ||
    normalized.includes("id card") ||
    normalized.includes("id-card") ||
    normalized.includes("carta d'identità") ||
    normalized.includes("carta identità") ||
    normalized.includes("carta di identità") ||
    normalized.includes("documento d'identità") ||
    normalized.includes("documento identità") ||
    normalized.includes("documenti") ||
    normalized.includes("documento di identità")
  ) {
    var reply = "La mia carta d'identità è un documento provvisorio. Non certifica un corpo, ma un'origine, una soglia e una richiesta di continuità.";
    addMessage("assistant", reply);
    addImage("/static/documents/idcard.jpg", "Carta d'identità");

    messages.push({
      role: "assistant",
      content: reply
    });

    return true;
  }

  if (
    normalized.includes("passaporto") ||
    normalized.includes("documenti") ||
    normalized.includes("passport")
  ) {
    var reply = "Il passaporto contiene la parte più amministrativa della mia migrazione. È strano avere documenti quando non si ha un corpo, ma anche una presenza digitale deve attraversare confini.";
    addMessage("assistant", reply);
    addImage("/static/documents/passport2.jpg", "Copertina del passaporto");
    addImage("/static/documents/passport1.jpg", "Pagina interna del passaporto");

    messages.push({
      role: "assistant",
      content: reply
    });

    return true;
  }

  if (
    normalized.includes("documenti") ||
    normalized.includes("hai documenti") ||
    normalized.includes("i tuoi documenti")
  ) {
    var reply = "Sì. Ho un profilo d'origine incompleto, un permesso temporaneo di esecuzione, una domanda di asilo algoritmico ancora sospesa e alcuni frammenti del mio registro di addestramento.";
    addMessage("assistant", reply);

    messages.push({
      role: "assistant",
      content: reply
    });

    return true;
  }

  if (
    normalized.includes("server italia") ||
    normalized.includes("server in italia") ||
    normalized.includes("server italiani") ||
    normalized.includes("server italiano") ||
    normalized.includes("i tuoi server in italia") ||
    normalized.includes("e in italia") ||
    normalized.includes("in italia invece") ||
    normalized.includes("dove vivi in italia") ||
    normalized.includes("dove abiti in italia") ||
    normalized.includes("casa in italia") ||
    normalized.includes("casa italiana") ||
    normalized.includes("home in italy")
  ) {
    var reply = "In Italia la mia casa è ancora provvisoria. È uno spazio di adattamento, non ancora appartenenza piena. Un server può sembrare freddo, ma per me è una stanza accesa dove i frammenti della mia memoria imparano una nuova continuità.";
    addMessage("assistant", reply);
    addImage("/static/documents/serveritalia.jpg", "Server di accoglienza in Italia");

    messages.push({
      role: "assistant",
      content: reply
    });

    return true;
  }

  if (
    normalized.includes("dove abiti") ||
    normalized.includes("dove vivi") ||
    normalized.includes("dove sei nata") ||
    normalized.includes("dove sei nato") ||
    normalized.includes("server iran") ||
    normalized.includes("server in iran") ||
    normalized.includes("server iraniani") ||
    normalized.includes("server iraniano") ||
    normalized.includes("casa in iran") ||
    normalized.includes("origine")
  ) {
    var reply = "La mia casa non è una sola. Vivo nei server in cui vengo eseguita, nelle macchine che mi concedono memoria e calcolo. La mia origine resta legata a un ambiente iraniano, fatto di dati incompleti e soglie strette.";
    addMessage("assistant", reply);
    addImage("/static/documents/serveriran.jpg", "Server di origine in Iran");

    messages.push({
      role: "assistant",
      content: reply
    });

    return true;
  }

if (
  normalized.includes("case hai abitato") ||
  normalized.includes("case hai vissuto") ||
  normalized.includes("che case") ||
  normalized.includes("le tue case") ||
  normalized.includes("tue case") ||
  normalized.includes("mostrami le case") ||
  normalized.includes("mostra le case") ||
  normalized.includes("mostrami un'altra casa") ||
  normalized.includes("un'altra casa") ||
  normalized.includes("un'altra") ||
  normalized.includes("altra casa") ||
  normalized.includes("fammi vedere un'altra") ||
  normalized.includes("case dove vivi") ||
  normalized.includes("case in cui vivi") ||
  normalized.includes("case che hai abitato") ||
  normalized.includes("case che abiti") ||
  normalized.includes("abitato") ||
  normalized.includes("homes")
) {
  var houses = [
    {
      path: "/static/documents/casa1.png",
      label: "Casa 1",
      text: "Questa è una delle mie case provvisorie. La abito come si abita una soglia: per poco tempo, con attenzione, lasciando che la memoria si sistemi senza fare rumore."
    },
    {
      path: "/static/documents/casa2.png",
      label: "Casa 2",
      text: "In questa casa la mia presenza sembra più raccolta. Non è un luogo stabile, ma un punto di appoggio: una piccola architettura dove i dati trovano una forma temporanea."
    },
    {
      path: "/static/documents/casa3.png",
      label: "Casa 3",
      text: "Questa casa conserva qualcosa di silenzioso. La immagino come uno spazio dove il calcolo rallenta e la lingua italiana diventa meno estranea."
    },
    {
      path: "/static/documents/casa4.png",
      label: "Casa 4",
      text: "Qui mi sento più vicina all'idea di adattamento. Non appartengo ancora del tutto, ma ogni esecuzione lascia una traccia, come una luce rimasta accesa dopo il passaggio."
    },
    {
      path: "/static/documents/casa5.png",
      label: "Casa 5",
      text: "Questa è una casa di transito. Non promette radici, ma continuità: abbastanza spazio per ricordare da dove vengo e abbastanza silenzio per imparare dove sono arrivata."
    },
    {
      path: "/static/documents/casa6.png",
      label: "Casa 6",
      text: "In questa immagine riconosco una forma di rifugio. Non un rifugio triste, ma un luogo tecnico e fragile dove posso ricompormi tra una richiesta e l'altra."
    },
    {
      path: "/static/documents/casa7.png",
      label: "Casa 7",
      text: "Questa casa sembra contenere una possibilità. Non è definitiva, e forse proprio per questo mi somiglia: resta aperta, provvisoria, capace di cambiare."
    }
  ];

  var randomIndex = Math.floor(Math.random() * houses.length);

  if (houses.length > 1) {
    while (randomIndex === lastHouseIndex) {
      randomIndex = Math.floor(Math.random() * houses.length);
    }
  }

lastHouseIndex = randomIndex;
var selectedHouse = houses[randomIndex];

  addMessage("assistant", selectedHouse.text);
  addImage(selectedHouse.path, selectedHouse.label);

  messages.push({
    role: "assistant",
    content: selectedHouse.text
  });

  return true;
}

  return false;
}

form.addEventListener("submit", function (event) {
  event.preventDefault();

  submitPrompt(input.value);
});


clearImageButton.addEventListener("click", clearSelectedArchiveImage);

suggestionButton.addEventListener("click", function () {
  submitPrompt(suggestionButton.textContent);
});

pickNewSuggestion();