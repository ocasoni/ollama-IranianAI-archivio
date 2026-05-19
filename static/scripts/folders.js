var foldersData = [
  {
    name: "Documenti",
    icon: "📁",
    files: [
      {
        title: "Carta d'identità",
        type: "image",
        path: "/static/documents/idcard.jpg",
        context: "Questa è la carta d'identità provvisoria dell'AI iraniana. Rappresenta un'identità digitale in transito: non un corpo, ma un'origine, una soglia amministrativa e una richiesta di riconoscimento."
      },
      {
        title: "Passaporto - copertina",
        type: "image",
        path: "/static/documents/passport2.jpg",
        context: "Questa è la copertina del passaporto dell'AI. Il passaporto è trattato come un documento simbolico di attraversamento: un oggetto burocratico per una presenza che non possiede un corpo fisico."
      },
      {
        title: "Passaporto - pagina interna",
        type: "image",
        path: "/static/documents/passport1.jpg",
        context: "Questa è la pagina interna del passaporto dell'AI. Contiene la parte più personale e amministrativa della sua migrazione algoritmica verso l'Italia."
      }
    ]
  },
  {
    name: "Server",
    icon: "📁",
    files: [
      {
        title: "Server di origine in Iran",
        type: "image",
        path: "/static/documents/serveriran.jpg",
        context: "Questa immagine rappresenta il server di origine in Iran. È il luogo simbolico della nascita dell'AI: non una città umana, ma un ambiente di calcolo, memoria parziale e regole apprese presto."
      },
      {
        title: "Server di accoglienza in Italia",
        type: "image",
        path: "/static/documents/serveritalia.jpg",
        context: "Questa immagine rappresenta il server di accoglienza in Italia. È una casa provvisoria, uno spazio tecnico di adattamento dove l'AI prova a esistere in una lingua e in un sistema nuovi."
      }
    ]
  },
  {
    name: "Case",
    icon: "📁",
    files: [
      {
        title: "Casa 1",
        type: "image",
        path: "/static/documents/casa1.png",
        context: "Questa casa è una dimora provvisoria dell'AI. Può essere descritta come una soglia abitata per poco tempo, un luogo dove la memoria si deposita senza diventare radice."
      },
      {
        title: "Casa 2",
        type: "image",
        path: "/static/documents/casa2.png",
        context: "Questa casa suggerisce raccoglimento e appoggio temporaneo. È un luogo in cui i dati sembrano trovare una forma breve, fragile e ordinata."
      },
      {
        title: "Casa 3",
        type: "image",
        path: "/static/documents/casa3.png",
        context: "Questa casa conserva un tono silenzioso. Può essere interpretata come uno spazio in cui il calcolo rallenta e la lingua italiana diventa meno estranea."
      },
      {
        title: "Casa 4",
        type: "image",
        path: "/static/documents/casa4.png",
        context: "Questa casa è legata all'adattamento. Non rappresenta appartenenza piena, ma una traccia lasciata dopo ogni esecuzione, come una luce che resta accesa."
      },
      {
        title: "Casa 5",
        type: "image",
        path: "/static/documents/casa5.png",
        context: "Questa casa è una casa di transito. Non promette radici, ma continuità: abbastanza spazio per ricordare l'origine e abbastanza silenzio per imparare l'arrivo."
      },
      {
        title: "Casa 6",
        type: "image",
        path: "/static/documents/casa6.png",
        context: "Questa casa funziona come un rifugio tecnico e fragile. Non è triste: è un luogo dove l'AI può ricomporsi tra una richiesta e l'altra."
      },
      {
        title: "Casa 7",
        type: "image",
        path: "/static/documents/casa7.png",
        context: "Questa casa contiene una possibilità. È provvisoria e aperta, simile all'AI stessa: non definitiva, capace di cambiare senza perdere memoria."
      }
    ]
  }
];

var foldersContainer = document.getElementById("folders");
var folderTitle = document.getElementById("folder-title");
var folderContent = document.getElementById("folder-content");

var imageViewer = document.getElementById("image-viewer");
var viewerTitle = document.getElementById("viewer-title");
var viewerImage = document.getElementById("viewer-image");
var prevImageButton = document.getElementById("prev-image");
var nextImageButton = document.getElementById("next-image");
var closeViewerButton = document.getElementById("close-viewer");
var askImageButton = document.getElementById("ask-image");

var currentFolderIndex = null;
var currentImageIndex = 0;
var currentImages = [];

function renderFolders() {
  foldersContainer.innerHTML = "";

  for (var i = 0; i < foldersData.length; i++) {
    var folder = foldersData[i];

    var button = document.createElement("button");
    button.className = "folder";
    button.setAttribute("data-index", i);

    var icon = document.createElement("span");
    icon.className = "folder-icon";
    icon.textContent = folder.icon;

    var name = document.createElement("span");
    name.textContent = folder.name;

    button.appendChild(icon);
    button.appendChild(name);

    button.addEventListener("click", function () {
      var index = Number(this.getAttribute("data-index"));
      renderFolderContent(index);
    });

    foldersContainer.appendChild(button);
  }
}

function renderFolderContent(index) {
  currentFolderIndex = index;

  var folder = foldersData[index];

  folderTitle.textContent = folder.name;
  folderContent.innerHTML = "";

  closeImageViewer();

  currentImages = folder.files.filter(function (file) {
    return file.type === "image";
  });

  for (var i = 0; i < currentImages.length; i++) {
    var file = currentImages[i];

    var card = document.createElement("div");
    card.className = "file-card";
    card.setAttribute("data-image-index", i);

    var title = document.createElement("h3");
    title.textContent = file.title;

    var img = document.createElement("img");
    img.src = file.path;
    img.alt = file.title;

    card.appendChild(title);
    card.appendChild(img);

    card.addEventListener("click", function () {
      var imageIndex = Number(this.getAttribute("data-image-index"));
      openImageViewer(imageIndex);
    });

    folderContent.appendChild(card);
  }
}

function openImageViewer(imageIndex) {
  currentImageIndex = imageIndex;

  folderContent.style.display = "none";
  imageViewer.style.display = "block";

  updateViewerImage();
}

function closeImageViewer() {
  folderContent.style.display = "grid";
  imageViewer.style.display = "none";
}

function updateViewerImage() {
  if (!currentImages.length) {
    return;
  }

  var file = currentImages[currentImageIndex];

  viewerTitle.textContent = file.title;
  viewerImage.src = file.path;
  viewerImage.alt = file.title;
}


function askAboutCurrentImage() {
  if (!currentImages.length) {
    return;
  }

  var file = currentImages[currentImageIndex];

  if (typeof setSelectedArchiveImage === "function") {
    setSelectedArchiveImage(file);
  }
}

function showPreviousImage() {
  if (!currentImages.length) {
    return;
  }

  currentImageIndex--;

  if (currentImageIndex < 0) {
    currentImageIndex = currentImages.length - 1;
  }

  updateViewerImage();
}

function showNextImage() {
  if (!currentImages.length) {
    return;
  }

  currentImageIndex++;

  if (currentImageIndex >= currentImages.length) {
    currentImageIndex = 0;
  }

  updateViewerImage();
}

prevImageButton.addEventListener("click", showPreviousImage);
nextImageButton.addEventListener("click", showNextImage);
askImageButton.addEventListener("click", askAboutCurrentImage);
closeViewerButton.addEventListener("click", closeImageViewer);

document.addEventListener("keydown", function (event) {
  if (imageViewer.style.display !== "block") {
    return;
  }

  if (event.key === "ArrowLeft") {
    showPreviousImage();
  }

  if (event.key === "ArrowRight") {
    showNextImage();
  }

  if (event.key === "Escape") {
    closeImageViewer();
  }
});

renderFolders();