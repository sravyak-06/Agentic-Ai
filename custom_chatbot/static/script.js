// ============================================
// UPLOAD DOCUMENT
// ============================================

document.getElementById("uploadForm").addEventListener(
    "submit",
    async function(event) {

        event.preventDefault();

        const fileInput =
            document.getElementById("fileInput");

        const status =
            document.getElementById("status");


        // Check file

        if (fileInput.files.length === 0) {

            status.innerText =
                "Please select a document.";

            return;
        }


        const formData = new FormData();

        formData.append(
            "file",
            fileInput.files[0]
        );


        status.innerText =
            "Uploading document...";


        try {

            const response = await fetch(
                "/upload",
                {
                    method: "POST",
                    body: formData
                }
            );


            const data =
                await response.json();


            if (response.ok) {

                status.innerText =
                    "✅ " + data.message;

            } else {

                status.innerText =
                    "❌ " + data.error;
            }


        } catch (error) {

            status.innerText =
                "❌ Upload failed: " +
                error.message;
        }

    }
);


// ============================================
// ADD WEBSITE
// ============================================

async function addWebsite() {

    const websiteInput =
        document.getElementById("website");

    const status =
        document.getElementById("status");


    const url =
        websiteInput.value.trim();


    if (!url) {

        status.innerText =
            "Please enter a website URL.";

        return;
    }


    status.innerText =
        "Adding website...";


    try {

        const response = await fetch(
            "/website",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify({
                    url: url
                })
            }
        );


        const data =
            await response.json();


        if (response.ok) {

            status.innerText =
                "✅ " + data.message;

        } else {

            status.innerText =
                "❌ " + data.error;
        }


    } catch (error) {

        status.innerText =
            "❌ Website error: " +
            error.message;
    }
}


// ============================================
// ASK QUESTION
// ============================================

async function askQuestion() {

    const questionInput =
        document.getElementById("chatQuestion");

    const question =
        questionInput.value.trim();


    if (!question) {

        return;
    }


    // Display user message

    addMessage(
        question,
        "user"
    );


    questionInput.value = "";


    // Display thinking

    addMessage(
        "Thinking...",
        "bot"
    );


    try {

        const response = await fetch(
            "/ask",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify({
                    question: question
                })
            }
        );


        const data =
            await response.json();


        // Remove "Thinking..."
        const messages =
            document.querySelectorAll(
                "#chatWindow .message"
            );

        if (messages.length > 0) {

            messages[
                messages.length - 1
            ].remove();
        }


        if (response.ok) {

            addMessage(
                data.answer,
                "bot"
            );

        } else {

            addMessage(
                "❌ " + data.error,
                "bot"
            );
        }


    } catch (error) {

        addMessage(
            "❌ Error: " +
            error.message,
            "bot"
        );
    }
}


// ============================================
// ADD MESSAGE
// ============================================

function addMessage(
    text,
    type
) {

    const chatWindow =
        document.getElementById(
            "chatWindow"
        );


    const message =
        document.createElement(
            "div"
        );

    message.className =
        "message " + type;


    const avatar =
        document.createElement(
            "div"
        );

    avatar.className =
        "avatar";

    avatar.innerText =
        type === "bot"
            ? "🤖"
            : "👤";


    const content =
        document.createElement(
            "div"
        );

    content.className =
        "message-content";


    content.innerText =
        text;


    message.appendChild(
        avatar
    );

    message.appendChild(
        content
    );


    chatWindow.appendChild(
        message
    );


    // Scroll to bottom

    chatWindow.scrollTop =
        chatWindow.scrollHeight;
}


// ============================================
// ENTER KEY
// ============================================

function handleEnter(event) {

    if (event.key === "Enter") {

        event.preventDefault();

        askQuestion();
    }
}