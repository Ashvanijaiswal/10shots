let sessionId = null;
let selectedCategory = "all";
let maxQuestions = 10;
let selectedShots = 10;

const startScreen = document.getElementById("start-screen");
const gameScreen = document.getElementById("game-screen");
const catButtons = document.querySelectorAll(".cat-btn[data-category]");
const shotButtons = document.querySelectorAll(".shot-btn[data-shots]");
const startBtn = document.getElementById("start-btn");
const categoryBadge = document.getElementById("category-badge");
const shotsText = document.getElementById("shots-text");
const progressFill = document.getElementById("progress-fill");
const feed = document.getElementById("feed");
const askForm = document.getElementById("ask-form");
const questionInput = document.getElementById("question-input");
const askBtn = document.getElementById("ask-btn");
const giveUpBtn = document.getElementById("give-up-btn");
const resultBanner = document.getElementById("result-banner");
const resultTitle = document.getElementById("result-title");
const resultSubtitle = document.getElementById("result-subtitle");
const playAgainBtn = document.getElementById("play-again-btn");

catButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    catButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    selectedCategory = btn.dataset.category;
  });
});

shotButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    shotButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    selectedShots = Number(btn.dataset.shots);
  });
});

startBtn.addEventListener("click", startGame);
playAgainBtn.addEventListener("click", () => {
  gameScreen.classList.add("hidden");
  startScreen.classList.remove("hidden");
});

giveUpBtn.addEventListener("click", async () => {
  if (!sessionId) return;
  giveUpBtn.disabled = true;
  try {
    const res = await fetch("/api/give-up", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId }),
    });
    const data = await res.json();
    endGame(false, data.secret_word, data.questions_used, true);
  } catch (err) {
    console.error(err);
  } finally {
    giveUpBtn.disabled = false;
  }
});

async function startGame() {
  startBtn.disabled = true;
  startBtn.textContent = "Starting...";

  try {
    const res = await fetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        category: selectedCategory,
        max_questions: selectedShots,
      }),
    });
    const data = await res.json();

    sessionId = data.session_id;
    maxQuestions = data.max_questions;

    categoryBadge.textContent = data.category.toUpperCase();
    updateProgress(0);
    feed.innerHTML = `<div class="system-msg">I have a secret word in mind. Ask a Yes/No question below!</div>`;
    resultBanner.classList.add("hidden");
    askForm.classList.remove("hidden");
    giveUpBtn.classList.remove("hidden");
    questionInput.value = "";

    startScreen.classList.add("hidden");
    gameScreen.classList.remove("hidden");
    questionInput.focus();
  } catch (err) {
    alert("Could not start game. Is FastAPI running?");
    console.error(err);
  } finally {
    startBtn.disabled = false;
    startBtn.textContent = "Start Game";
  }
}

askForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = questionInput.value.trim();
  if (!question || !sessionId) return;

  askBtn.disabled = true;
  questionInput.disabled = true;
  askBtn.textContent = "...";

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, question }),
    });

    if (!res.ok) {
      const errData = await res.json();
      alert(errData.detail || "Something went wrong.");
      return;
    }

    const data = await res.json();
    addTurn(question, data.answer, data.questions_used);
    updateProgress(data.questions_used);
    questionInput.value = "";

    if (data.game_over) {
      endGame(data.won, data.secret_word, data.questions_used, false);
    }
  } catch (err) {
    alert("Network error while asking the referee.");
    console.error(err);
  } finally {
    askBtn.disabled = false;
    questionInput.disabled = false;
    askBtn.textContent = "Ask";
    questionInput.focus();
  }
});

function addTurn(question, answer, qNum) {
  const row = document.createElement("div");
  row.className = "turn";

  const qDiv = document.createElement("div");
  qDiv.className = "turn-q";
  const label = answer === "Invalid" ? "[—]" : `[#${qNum}]`;
  qDiv.innerHTML = `<span>${label}</span>${escapeHtml(question)}`;

  const badge = document.createElement("div");
  badge.className = `badge badge-${answer}`;
  badge.textContent = answer;

  row.appendChild(qDiv);
  row.appendChild(badge);
  feed.appendChild(row);
  feed.scrollTop = feed.scrollHeight;
}

function updateProgress(used) {
  shotsText.textContent = `Shot ${used} / ${maxQuestions}`;
  const pct = Math.min(100, (used / maxQuestions) * 100);
  progressFill.style.width = `${pct}%`;
}

function endGame(won, secretWord, used, gaveUp) {
  askForm.classList.add("hidden");
  giveUpBtn.classList.add("hidden");
  resultBanner.classList.remove("hidden");

  if (won) {
    resultTitle.textContent = "You Cracked It!";
    resultSubtitle.textContent = `The secret word was "${secretWord}". You won in ${used} shot(s)!`;
  } else if (gaveUp) {
    resultTitle.textContent = "Game Over";
    resultSubtitle.textContent = `You gave up after ${used} shot(s). The secret word was "${secretWord}".`;
  } else {
    resultTitle.textContent = "Out of Shots!";
    resultSubtitle.textContent = `The secret word was "${secretWord}". Better luck next time!`;
  }
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}