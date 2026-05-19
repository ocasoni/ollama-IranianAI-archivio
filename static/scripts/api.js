function sendMessages(messages, onSuccess, onError) {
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

      return response.json();
    })
    .then(function (data) {
      if (onSuccess) onSuccess(data);
    })
    .catch(function (error) {
      if (onError) onError(error);
    });
}