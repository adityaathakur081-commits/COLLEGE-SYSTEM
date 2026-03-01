// const history = []; // Store Q&A

// document.getElementById("uploadForm").addEventListener("submit", async (e) => {
//     e.preventDefault();
//     const fileInput = document.getElementById("fileInput");
//     const file = fileInput.files[0];

//     if (!file) {
//         alert("Please select a file to upload.");
//         return;
//     }

//     const uploadMessage = document.getElementById("uploadMessage");
//     const formData = new FormData();
//     formData.append("file", file);

//     uploadMessage.textContent = "Processing file, please wait...";
//     uploadMessage.style.color = "blue";
//     uploadMessage.style.display = "block";

//     try {
//         const response = await fetch("/upload", {
//             method: "POST",
//             body: formData,
//         });

//         const data = await response.json();
//         if (response.ok) {
//             uploadMessage.textContent = data.message;
//             uploadMessage.style.color = "green";
//         } else {
//             uploadMessage.textContent = data.message;
//             uploadMessage.style.color = "red";
//         }
//     } catch (error) {
//         console.error("Error uploading file:", error);
//         uploadMessage.textContent = "An error occurred during file upload.";
//         uploadMessage.style.color = "red";
//     }
// });

// document.getElementById("searchForm").addEventListener("submit", async (e) => {
//     e.preventDefault();

//     const question = document.getElementById("query").value.trim();
//     if (!question) return;

//     const chatContainer = document.getElementById("chatContainer");
//     const loadingMessageId = `loading-${Date.now()}`;
//     const qaDiv = document.createElement("div");
//     qaDiv.classList.add("qa-block");
//     qaDiv.id = loadingMessageId;
//     qaDiv.innerHTML = `<div class="answer"><strong>A:</strong> Loading...</div>`;
//     chatContainer.prepend(qaDiv);

//     try {
//         const response = await fetch("/search", {
//             method: "POST",
//             headers: { "Content-Type": "application/json" },
//             body: JSON.stringify({ query: question })
//         });

//         const data = await response.json();
//         const answer = data.answer || "No answer found.";
//         const source = data.source || "";

//         history.unshift({ question, answer, source });

//         if (history.length > 5) {
//             history.pop();
//         }

//         document.getElementById(loadingMessageId).remove();
//         updateChatUI();

//     } catch (error) {
//         console.error("Error fetching data:", error);
//         document.getElementById(loadingMessageId).remove();
//         const errorDiv = document.createElement("div");
//         errorDiv.classList.add("qa-block");
//         errorDiv.innerHTML = `<div class="answer" style="color: red;"><strong>A:</strong> An error occurred. Please try again.</div>`;
//         chatContainer.prepend(errorDiv);
//     }

//     document.getElementById("query").value = "";
// });

// function formatText(text) {
//     return text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
// }

// function updateChatUI() {
//     const chatContainer = document.getElementById("chatContainer");
//     chatContainer.innerHTML = "";

//     history.forEach((item, index) => {
//         const qaDiv = document.createElement("div");
//         qaDiv.classList.add("qa-block");

//         qaDiv.innerHTML = `
//             <div class="question"><strong>Q:</strong> ${item.question}</div>
//             <div id="answer-${index}" class="answer"><strong>A:</strong> ${formatText(item.answer)}</div>
//             ${item.source ? `<div class="source" style="font-size: 0.9em; color: gray; margin-top: 4px;">Source: ${item.source}</div>` : ''}
//         `;
//         chatContainer.appendChild(qaDiv);

//         const answerDiv = document.getElementById(`answer-${index}`);
//         const maxHeight = parseFloat(window.getComputedStyle(answerDiv).maxHeight);

//         if (answerDiv.scrollHeight > maxHeight) {
//             const readMoreLink = document.createElement("a");
//             readMoreLink.href = "#";
//             readMoreLink.classList.add("read-more");
//             readMoreLink.textContent = "Read More";

//             readMoreLink.addEventListener("click", (e) => {
//                 e.preventDefault();
//                 answerDiv.classList.toggle("expanded");
//                 readMoreLink.textContent = answerDiv.classList.contains("expanded") ? "Read Less" : "Read More";
//             });

//             qaDiv.appendChild(readMoreLink);
//         }

//         // --- Speaker Button ---
//         const speakerBtn = document.createElement("button");
//         speakerBtn.textContent = "🔊 Speak";
//         speakerBtn.style.marginLeft = "10px";
//         speakerBtn.style.cursor = "pointer";

//         speakerBtn.addEventListener("click", () => {
//             const utter = new SpeechSynthesisUtterance(item.answer.replace(/<[^>]*>?/gm, ''));
//             window.speechSynthesis.speak(utter);
//         });

//         qaDiv.appendChild(speakerBtn);
//     });
// }






// script.js

const messagesDiv = document.getElementById("messages");
const inputField = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const questionsList = document.getElementById("questionsList");
const uploadForm = document.getElementById("uploadForm");
const fileInput = document.getElementById("fileInput");
const uploadMessage = document.getElementById("uploadMessage");
const history = []; // To store chat history

// Event listeners
sendBtn.addEventListener("click", sendMessage);
inputField.addEventListener("keypress", e => {
    if (e.key === "Enter") sendMessage();
});
uploadForm.addEventListener("submit", uploadFile);

/**
 * Handles the file upload process.
 * Prevents the default form submission, validates the file,
 * and sends an AJAX request to the backend's /upload endpoint.
 */
async function uploadFile(e) {
    e.preventDefault();
    const file = fileInput.files[0];
    if (!file) {
        uploadMessage.textContent = "Please select a file to upload.";
        uploadMessage.style.color = "red";
        uploadMessage.style.display = "block";
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    uploadMessage.textContent = "Processing file, please wait...";
    uploadMessage.style.color = "blue";
    uploadMessage.style.display = "block";

    try {
        const response = await fetch("/upload", {
            method: "POST",
            body: formData
        });

        const data = await response.json();
        uploadMessage.textContent = data.message;
        uploadMessage.style.color = response.ok ? "green" : "red";
    } catch (error) {
        console.error("Error uploading file:", error);
        uploadMessage.textContent = "An error occurred during file upload.";
        uploadMessage.style.color = "red";
    }
}

/**
 * Handles sending a user message.
 * Appends the user's message, displays a "thinking" message,
 * and sends an AJAX request to the backend's /search endpoint.
 */
async function sendMessage() {
    const text = inputField.value.trim();
    if (!text) return;

    appendMessage(text, "user");
    addToSidebar(text);
    inputField.value = "";

    // Thinking placeholder
    const typingMsg = document.createElement("div");
    typingMsg.classList.add("msg", "bot", "typing");
    typingMsg.innerHTML = `<span class="dot">Thinking</span><span class="dot">.</span><span class="dot">.</span><span class="dot">.</span>`;
    messagesDiv.appendChild(typingMsg);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;

    try {
        const response = await fetch("/search", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query: text })
        });
        const data = await response.json();
        const reply = data.answer || "Sorry, I couldn't understand that.";
        const source = data.source || "";

        messagesDiv.removeChild(typingMsg);
        appendMessage(reply, "bot", source);

        history.unshift({ question: text, answer: reply, source: source });
        if (history.length > 5) history.pop();

    } catch (err) {
        messagesDiv.removeChild(typingMsg);
        appendMessage("⚠️ Error connecting to server", "bot");
        console.error(err);
    }
}

/**
 * Appends a new message to the chat display.
 * @param {string} text The message content.
 * @param {string} type The type of message ('user' or 'bot').
 * @param {string} [source=''] The source of the information (optional, for 'bot' messages).
 */
function appendMessage(text, type, source = "") {
    const msg = document.createElement("div");
    msg.classList.add("msg", type);
    const senderName = type === "user" ? "You" : "Assistant";

    text = text.replace(/\*\*(.*?)\*\*/g, "<b>$1</b>");
    text = text.replace(/^\d+\.\s(.*)$/gm, "<li>$1</li>");
    if (text.includes("<li>")) text = `<ul>${text}</ul>`;

    const contentDiv = document.createElement("div");
    contentDiv.innerHTML = `<div class="sender">${senderName}</div>` + text;

    if (source && type === "bot") {
        const sourceDiv = document.createElement("div");
        sourceDiv.innerHTML = `<div class="source" style="font-size: 0.8em; color: #555; margin-top: 8px;">Source: ${source}</div>`;
        contentDiv.appendChild(sourceDiv);
    }

    if (type === "bot") {
        const speakBtn = document.createElement("button");
        speakBtn.innerHTML = "🔊";
        speakBtn.classList.add("speak-btn");
        speakBtn.addEventListener("click", () => speakText(text));
        msg.appendChild(contentDiv);
        msg.appendChild(speakBtn);
    } else {
        msg.appendChild(contentDiv);
    }

    // Read More functionality
    const lines = text.split("\n");
    if (lines.length > 6) {
        const preview = lines.slice(0, 6).join("\n");
        const remaining = lines.slice(6).join("\n");
        contentDiv.innerHTML = `<div class="sender">${senderName}</div>
                        <div class="preview">${preview}</div>
                        <div class="more">${remaining}</div>
                        <button class="read-more">Read More</button>`;
        const moreDiv = contentDiv.querySelector(".more");
        contentDiv.querySelector(".read-more").addEventListener("click", () => {
            moreDiv.classList.toggle("show");
            contentDiv.querySelector(".read-more").textContent = moreDiv.classList.contains("show") ? "Read Less" : "Read More";
        });
    }

    messagesDiv.appendChild(msg);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

/**
 * Adds a question to the sidebar for quick reference.
 * @param {string} question The question text.
 */
function addToSidebar(question) {
    const qDiv = document.createElement("div");
    qDiv.classList.add("sidebar-question");
    qDiv.textContent = question;
    questionsList.appendChild(qDiv);
}

/**
 * Converts text to speech using the Web Speech API.
 * @param {string} text The text to be spoken.
 */
function speakText(text) {
    const utter = new SpeechSynthesisUtterance(text);
    const voices = window.speechSynthesis.getVoices();
    const maleVoice = voices.find(v => v.name.toLowerCase().includes("male") || v.lang.startsWith("en"));
    if (maleVoice) utter.voice = maleVoice;
    utter.rate = 1;
    utter.pitch = 1;
    window.speechSynthesis.speak(utter);
}

window.speechSynthesis.onvoiceschanged = () => {};