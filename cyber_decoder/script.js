const autoMode = document.getElementById("autoMode");
const algoSelect = document.getElementById("algoSelect");
const algoKey = document.getElementById("algoKey");
const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const inputText = document.getElementById("inputText");
const charCounter = document.getElementById("charCounter");
const decodeBtn = document.getElementById("decodeBtn");
const clearBtn = document.getElementById("clearBtn");
const outputText = document.getElementById("outputText");
const detectedMethod = document.getElementById("detectedMethod");
const elapsedTime = document.getElementById("elapsedTime");
const downloadBtn = document.getElementById("downloadBtn");
const copyBtn = document.getElementById("copyBtn");
const autoDelete = document.getElementById("autoDelete");
const countdownLabel = document.getElementById("countdownLabel");

let selfDestructTimer = null;
let countdownInterval = null;

// Динамическое управление доступностью полей выбора алгоритма и ключа
function updateFieldsState() {
  algoSelect.disabled = autoMode.checked;
  if (autoMode.checked) {
    algoKey.disabled = true;
    algoKey.placeholder = "Ключ/Сдвиг...";
  } else {
    const mode = algoSelect.value;
    if (mode === "caesar") {
      algoKey.disabled = false;
      algoKey.placeholder = "Сдвиг (число)";
    } else if (mode === "vigenere") {
      algoKey.disabled = false;
      algoKey.placeholder = "Ключ (текст)";
    } else {
      algoKey.disabled = true;
      algoKey.placeholder = "Не нужен";
      algoKey.value = "";
    }
  }
}

autoMode.addEventListener("change", updateFieldsState);
algoSelect.addEventListener("change", updateFieldsState);

// Подсчет символов во вводе
inputText.addEventListener("input", () => {
  charCounter.textContent = `Символов: ${inputText.value.length}`;
});

// Клик по дроп-зоне
dropZone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", handleFileSelect);

function handleFileSelect(e) {
  const file = e.target.files[0];
  if (!file) return;

  const reader = new FileReader();
  reader.onload = (event) => {
    inputText.value = event.target.result;
    charCounter.textContent = `Символов: ${inputText.value.length}`;
    dropZone.querySelector(".drop-zone__prompt").textContent =
      `Файл: ${file.name} (${(file.size / 1024).toFixed(2)} КБ)`;
  };
  reader.readAsText(file);
}

// Эффекты перетаскивания файлов
["dragover", "dragleave", "drop"].forEach((evName) =>
  dropZone.addEventListener(evName, (e) => e.preventDefault()),
);
dropZone.addEventListener("dragover", () =>
  dropZone.classList.add("drop-zone--over"),
);
["dragleave", "drop"].forEach((evName) =>
  dropZone.addEventListener(evName, () =>
    dropZone.classList.remove("drop-zone--over"),
  ),
);
dropZone.addEventListener("drop", (e) => {
  const files = e.dataTransfer.files;
  if (files.length) {
    fileInput.files = files;
    handleFileSelect({ target: { files } });
  }
});

// Функция сброса и остановки таймеров
function resetDestructTimers() {
  if (selfDestructTimer) clearTimeout(selfDestructTimer);
  if (countdownInterval) clearInterval(countdownInterval);
  countdownLabel.classList.add("countdown-hide");
}

// Кнопка Очистить
clearBtn.addEventListener("click", () => {
  inputText.value = "";
  outputText.value = "";
  fileInput.value = "";
  algoKey.value = "";
  charCounter.textContent = "Символов: 0";
  dropZone.querySelector(".drop-zone__prompt").textContent =
    "Перетащите файл сюда или нажмите для выбора";
  detectedMethod.textContent = "Метод: Ожидание...";
  elapsedTime.textContent = "Время: --";
  downloadBtn.disabled = true;
  copyBtn.disabled = true;
  resetDestructTimers();
});

// Кнопка Скопировать
copyBtn.addEventListener("click", async () => {
  if (!outputText.value) return;
  try {
    await navigator.clipboard.writeText(outputText.value);
    const originalText = copyBtn.textContent;
    copyBtn.textContent = "СКОПИРОВАНО!";
    setTimeout(() => (copyBtn.textContent = originalText), 1500);
  } catch (err) {
    alert("Не удалось скопировать текст.");
  }
});

// Основная функция запроса на бэкенд
decodeBtn.addEventListener("click", async () => {
  const text = inputText.value.trim();
  if (!text) {
    alert("Введите текст или перетащите файл.");
    return;
  }

  resetDestructTimers();

  const mode = autoMode.checked ? "auto" : algoSelect.value;
  const key = algoKey.value.trim();

  decodeBtn.disabled = true;
  decodeBtn.textContent = "АНАЛИЗ...";

  try {
    const response = await fetch("http://127.0.0.1:8000/api/decode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, mode, key }),
    });

    const data = await response.json();

    if (data.success) {
      outputText.value = data.result;
      detectedMethod.textContent = `Метод: ${data.method}`;
      elapsedTime.textContent = `Время: ${data.elapsed_time}`;
      downloadBtn.disabled = false;
      copyBtn.disabled = false;

      // Запуск протокола Самоликвидации данных на экране
      if (autoDelete.checked) {
        let timeLeft = 30;
        countdownLabel.textContent = `Уничтожение через: ${timeLeft}с`;
        countdownLabel.classList.remove("countdown-hide");

        countdownInterval = setInterval(() => {
          timeLeft--;
          countdownLabel.textContent = `Уничтожение через: ${timeLeft}с`;
          if (timeLeft <= 0) clearInterval(countdownInterval);
        }, 1000);

        selfDestructTimer = setTimeout(() => {
          clearBtn.click();
        }, 30000);
      }
    } else {
      outputText.value = `Ошибка: ${data.error}`;
      detectedMethod.textContent = `Метод: Сбой`;
      elapsedTime.textContent = `Время: ${data.elapsed_time}`;
      downloadBtn.disabled = true;
      copyBtn.disabled = true;
    }
  } catch (error) {
    console.error(error);
    outputText.value =
      "Сбой сети. Убедитесь, что бэкенд-сервер на Python запущен.";
  } finally {
    decodeBtn.disabled = false;
    decodeBtn.textContent = "РАСШИФРОВАТЬ";
  }
});

// Скачивание файла
downloadBtn.addEventListener("click", () => {
  const text = outputText.value;
  if (!text) return;
  const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "decrypted_result.txt";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
});
