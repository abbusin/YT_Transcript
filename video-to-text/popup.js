const out = document.getElementById("out");

// This function runs inside the YouTube page, not inside the popup
async function readTranscript() {
  const wait = (ms) => new Promise((done) => setTimeout(done, ms));

  // YouTube has an old and a new transcript design, so look for both
  const findLines = () =>
    [
      ...document.querySelectorAll(
        "ytd-transcript-segment-renderer .segment-text, transcript-segment-view-model span[role='text']",
      ),
    ].filter((line) => line.checkVisibility());

  // If the transcript is closed, press YouTube's "Show transcript" button
  if (findLines().length === 0) {
    document
      .querySelector("ytd-video-description-transcript-section-renderer button")
      ?.click();
  }

  // Wait up to 10 seconds for the lines to appear
  for (let i = 0; i < 20 && findLines().length === 0; i++) {
    await wait(500);
  }

  return findLines()
    .map((line) => line.textContent.trim())
    .join(" ");
}

document.getElementById("get").onclick = async () => {
  out.value = "Reading...";
  try {
    const [tab] = await chrome.tabs.query({
      active: true,
      currentWindow: true,
    });
    const [{ result }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: readTranscript,
    });
    out.value =
      result ||
      "No text found. Check that this YouTube video has a transcript.";
  } catch (error) {
    out.value = "Could not read this page. Open a YouTube video and try again.";
  }
};

document.getElementById("copy").onclick = () =>
  navigator.clipboard.writeText(out.value);
document.getElementById("save").onclick = () => {
  const file = new Blob([out.value], { type: "text/plain" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = "transcript.txt";
  link.click();
};
