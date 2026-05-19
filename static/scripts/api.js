function sendMessages(messages, onToken, onError, onDone) {
  fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      messages: messages
    }),
  })
    .then(function (response) {
      if (!response.ok) {
        throw new Error("Errore del server");
      }

      var reader = response.body.getReader();
      var decoder = new TextDecoder();

      function readChunk() {
        reader.read().then(function (result) {
          if (result.done) {
            if (onDone) onDone();
            return;
          }

          var text = decoder.decode(result.value, { stream: true });
          onToken(text);

          readChunk();
        }).catch(function (error) {
          onError(error);
        });
      }

      readChunk();
    })
    .catch(function (error) {
      onError(error);
    });
}