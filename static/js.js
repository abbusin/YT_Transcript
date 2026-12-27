"use strict";

async function getTranscript() {
  const url = document.getElementById("url").value;
  const output = document.getElementById("output");
  output.textContent = "Loading...";

  const res = await fetch("/transcript", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url: url }),
  });
  const data = await res.json();
  if (data.error) {
    output.textContent = "Error:" + data.error;
  } else {
    output.textContent = data.transcript;
  }
}

function copy() {
  const output = document.getElementById("output");
  navigator.clipboard.writeText(output.textContent);
}
