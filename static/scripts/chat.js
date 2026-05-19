// -------------------------------------------------
// chat.js — Functions to display messages and
//           maintain conversation history
// -------------------------------------------------

var chat = document.getElementById("chat");

function addMessage(role, text) {
  var div = document.createElement("div");
  div.className = "msg msg-" + role;

  var span = document.createElement("span");
  span.className = "msg-content";
  span.textContent = text;

  div.appendChild(span);
  chat.appendChild(div);

  chat.scrollTop = chat.scrollHeight;

  return span;
}

function showThinking() {
  var div = document.createElement("div");
  div.className = "msg msg-assistant thinking";
  div.textContent = "Sto elaborando...";
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function hideThinking(thinkingDiv) {
  if (thinkingDiv && thinkingDiv.parentNode) {
    thinkingDiv.parentNode.removeChild(thinkingDiv);
  }
}

function addPdf(filePath, label) {
  var div = document.createElement("div");
  div.className = "msg msg-assistant";

  var title = document.createElement("div");
  title.textContent = label;

  var iframe = document.createElement("iframe");
  iframe.src = filePath;
  iframe.width = "100%";
  iframe.height = "400";

  div.appendChild(title);
  div.appendChild(iframe);
  chat.appendChild(div);

  chat.scrollTop = chat.scrollHeight;
}

function addImage(filePath, label) {
  var div = document.createElement("div");
  div.className = "msg msg-assistant";

  var title = document.createElement("div");
  title.textContent = label;

  var img = document.createElement("img");
  img.src = filePath;
  img.alt = label;
  img.width = 300;

  div.appendChild(title);
  div.appendChild(img);
  chat.appendChild(div);

  chat.scrollTop = chat.scrollHeight;
}


function addImageFromArchive(filePath, label) {
  var div = document.createElement("div");
  div.className = "msg msg-user";

  var title = document.createElement("div");
  title.textContent = label;

  var img = document.createElement("img");
  img.src = filePath;
  img.alt = label;
  img.width = 300;

  div.appendChild(title);
  div.appendChild(img);
  chat.appendChild(div);

  chat.scrollTop = chat.scrollHeight;
}