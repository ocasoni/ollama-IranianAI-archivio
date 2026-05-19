var form = document.getElementById("form");
var input = document.getElementById("input");
var sendButton = document.getElementById("send");
var suggestionButton = document.getElementById("suggestion-button");
var activeImageBox = document.getElementById("active-image-box");
var activeImageLabel = document.getElementById("active-image-label");
var clearImageButton = document.getElementById("clear-image");

var messages = [];
var isLoading = false;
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
    var imageId = selectedArchiveImage.id || "";
    var imageTitle = selectedArchiveImage.title || "";
    var imageCategory = selectedArchiveImage.category || "";
    var imageMemory = selectedArchiveImage.memory || "";

    messageContent =
      "L'utente sta facendo riferimento a un'immagine già selezionata e già visibile nella chat.\n\n" +
      "IMPORTANTE: questa immagine è già stata mostrata all'utente. Non includere di nuovo questa immagine nel campo images. Preferisci images: [].\n\n" +
      "Puoi usare questa immagine come contesto narrativo e memoria attiva, ma non devi riallegarla.\n\n" +
      "Titolo immagine attiva: " + imageTitle + "\n" +
      "Id immagine attiva: " + imageId + "\n" +
      "Categoria immagine attiva: " + imageCategory + "\n" +
      "Memoria collegata all'immagine: " + imageMemory + "\n\n" +
      "Messaggio dell'utente: " + prompt + "\n\n" +
      "Rispondi tenendo conto della memoria dell'immagine attiva. Se l'immagine appartiene alla categoria Case, parla come se avessi vissuto davvero lì. Non dire 'immagino', 'sembra', 'questa immagine mostra' o 'questa immagine rappresenta'.\n\n" +
      "Dato che l'immagine è già visibile nella chat, usa images: [] salvo richiesta esplicita di mostrare un'altra immagine diversa.";
  }

  var userMessage = {
    role: "user",
    content: messageContent
  };

  messages.push(userMessage);
  addMessage("user", prompt);

  input.value = "";

  pickNewSuggestion();

  sendButton.disabled = true;
  suggestionButton.disabled = true;
  isLoading = true;

  var thinkingDiv = showThinking();
  var fallbackReply = "La risposta è arrivata in forma incompleta. Resta una traccia breve, come un pacchetto perso tra due server.";

  sendMessages(
    messages,
    function (data) {
      hideThinking(thinkingDiv);
      var replyText = data && typeof data.reply === "string" && data.reply.trim() ? data.reply.trim() : fallbackReply;
      replyText = fixAssistantEnding(replyText);

      addMessage("assistant", replyText);

      var imagesToShow = data && Array.isArray(data.images) ? data.images : [];
      if (selectedArchiveImage) {
        imagesToShow = [];
      }

      var shownImageIds = [];
      if (imagesToShow.length > 0) {
        for (var i = 0; i < imagesToShow.length; i++) {
          var image = imagesToShow[i];

          if (!image || typeof image.path !== "string" || typeof image.title !== "string") {
            continue;
          }

          addImage(image.path, image.title);
          if (typeof image.id === "string") {
            shownImageIds.push(image.id);
          }
        }
      }

      var assistantMemoryContent = replyText;
      if (shownImageIds.length > 0) {
        assistantMemoryContent += "\n\n[IMAGES_SHOWN: " + shownImageIds.join(", ") + "]";
      }

      messages.push({
        role: "assistant",
        content: assistantMemoryContent
      });

      sendButton.disabled = false;
      suggestionButton.disabled = false;
      isLoading = false;
      input.focus();
    },

    function (error) {
      hideThinking(thinkingDiv);

      var errorMessage = "La risposta è arrivata in forma incompleta. Resta una traccia breve, come un pacchetto perso tra due server.";
      addMessage("assistant", errorMessage);

      messages.push({
        role: "assistant",
        content: errorMessage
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

  var imageId = getImageId(file);
  messages.push({
    role: "assistant",
    content: "[IMAGES_SHOWN: " + imageId + "]"
  });

  updateActiveImageBox();

  input.focus();
}

function getImageId(file) {
  if (file && file.id) return file.id;

  return (file && file.title ? file.title : "")
    .toLowerCase()
    .replace(/\s+/g, "")
    .replace(/[^a-z0-9_-]/g, "");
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

form.addEventListener("submit", function (event) {
  event.preventDefault();

  submitPrompt(input.value);
});


clearImageButton.addEventListener("click", clearSelectedArchiveImage);

suggestionButton.addEventListener("click", function () {
  submitPrompt(suggestionButton.textContent);
});

pickNewSuggestion();