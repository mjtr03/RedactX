
const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const selectedFilePanel = document.getElementById("selected-file");
const fileName = document.getElementById("file-name");
const fileSize = document.getElementById("file-size");
const removeFileButton = document.getElementById("remove-file");
const processButton = document.getElementById("process-button");
const uploadMessage = document.getElementById("upload-message");

const MAX_FILE_SIZE = 5 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".txt", ".csv", ".pdf"];

let selectedFile = null;

function formatFileSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) {
        return `${(bytes / 1024).toFixed(2)} KB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function showMessage(message, isError = false) {
    uploadMessage.textContent = message;
    uploadMessage.style.color = isError ? "#ff6b6b" : "#a5b4fc";
}

function resetFileSelection() {
    selectedFile = null;
    fileInput.value = "";
    selectedFilePanel.hidden = true;
    selectedFilePanel.classList.add("hidden");
    processButton.disabled = true;
    showMessage("Choose a file to get started.");
}

function handleFile(file) {
    if (!file) return;

    const extension = "." + file.name.split(".").pop().toLowerCase();

    if (!ALLOWED_EXTENSIONS.includes(extension)) {
        resetFileSelection();
        showMessage("Unsupported file type. Choose TXT, CSV, or PDF.", true);
        return;
    }

    if (file.size === 0) {
        resetFileSelection();
        showMessage("This file is empty. Choose another file.", true);
        return;
    }

    if (file.size > MAX_FILE_SIZE) {
        resetFileSelection();
        showMessage("File exceeds the 5 MB limit.", true);
        return;
    }

    selectedFile = file;

    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);

    selectedFilePanel.hidden = false;
    selectedFilePanel.classList.remove("hidden");
    processButton.disabled = false;

    showMessage("File ready for processing.");
}

// Browse files
fileInput.addEventListener("change", (event) => {
    handleFile(event.target.files[0]);
});

// Drag and drop
dropZone.addEventListener("dragenter", (event) => {
    event.preventDefault();
    dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragover", (event) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
    dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", (event) => {
    if (!dropZone.contains(event.relatedTarget)) {
        dropZone.classList.remove("drag-over");
    }
});

dropZone.addEventListener("drop", (event) => {
    event.preventDefault();
    event.stopPropagation();

    dropZone.classList.remove("drag-over");

    const file = event.dataTransfer.files[0];
    handleFile(file);
});

// Prevent browser navigation when a file is dropped elsewhere.
document.addEventListener("dragover", (event) => {
    event.preventDefault();
});

document.addEventListener("drop", (event) => {
    event.preventDefault();
    event.stopPropagation();
});

// Remove selected file
removeFileButton.addEventListener("click", resetFileSelection);



// ==========================================
// REDACTX API INTEGRATION
// ==========================================

const resultsSection = document.querySelector(".results-section");

const reportPanel = document.createElement("div");
reportPanel.id = "processing-report";
reportPanel.className = "selected-file hidden";

resultsSection.appendChild(reportPanel);

processButton.addEventListener("click", async () => {
    if (!selectedFile) return;

    processButton.disabled = true;
    processButton.textContent = "Processing...";
    showMessage("Uploading and scanning your document...");

    reportPanel.classList.add("hidden");
    reportPanel.replaceChildren();

    try {
        const formData = new FormData();
        formData.append("file", selectedFile);

        const response = await fetch("/api/process", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Processing failed.");
        }

        // Build report safely using textContent.
        const heading = document.createElement("h3");
        heading.textContent = "Document processed successfully";

        const filename = document.createElement("p");
        filename.textContent = `File: ${data.original_filename}`;

        const total = document.createElement("p");
        total.textContent = `Total redactions: ${data.total_redactions}`;

        const countsHeading = document.createElement("h4");
        countsHeading.textContent = "Detection breakdown";

        const countsList = document.createElement("ul");

        for (const [category, count] of Object.entries(data.redaction_counts)) {
            const item = document.createElement("li");
            item.textContent = `${category}: ${count}`;
            countsList.appendChild(item);
        }

        const timing = document.createElement("p");
        timing.textContent = `Processing time: ${data.processing_time_ms} ms`;

        const downloadLink = document.createElement("a");
        downloadLink.href = data.download_url;
        downloadLink.textContent = "Download redacted document";
        downloadLink.className = "browse-button";
        downloadLink.download = "";

        reportPanel.append(
            heading,
            filename,
            total,
            countsHeading,
            countsList,
            timing,
            downloadLink
        );

        reportPanel.classList.remove("hidden");

        // Update dashboard statistics.
        document.getElementById("documents-count").textContent =
            Number(document.getElementById("documents-count").textContent) + 1;

        document.getElementById("detections-count").textContent =
            Number(document.getElementById("detections-count").textContent) +
            data.total_redactions;

        document.getElementById("protected-count").textContent =
            Number(document.getElementById("protected-count").textContent) + 1;

        document.getElementById("empty-state").classList.add("hidden");

        showMessage("Redaction completed successfully.");

    } catch (error) {
        showMessage(error.message, true);

    } finally {
        processButton.disabled = !selectedFile;
        processButton.textContent = "Process document →";
    }
});
