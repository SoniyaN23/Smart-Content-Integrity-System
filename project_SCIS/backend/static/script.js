document.addEventListener('DOMContentLoaded', () => {

    /**
     * Toggles the visibility of the specific module's loading spinner.
     * @param {boolean} show - True to show, False to hide.
     */
    const toggleLoader = (show) => {
        // We assume the loader div has the ID 'loader' on all input pages
        const loader = document.getElementById('loader');
        if (loader) {
            loader.classList.toggle('hidden', !show);
        }
    };

    /**
     * Displays an error message using a native alert.
     * @param {string} message - The error message.
     */
    const displayError = (message) => {
        alert("Operation Failed: " + message);
        console.error("Frontend Error:", message);
    };

    /**
     * Stores result data and redirects to the appropriate result page.
     * @param {string} type - 'text', 'code', or 'pdf'.
     * @param {object} data - The JSON result from the backend.
     */
    const navigateToResult = (type, data) => {
        let storageKey, redirectPath;

        switch (type) {
            case 'text':
                storageKey = 'scanResult';
                redirectPath = '/result.html';
                break;
            case 'code':
                storageKey = 'code_result'; 
                redirectPath = '/result_code.html';
                break;
            case 'pdf':
                storageKey = 'pdf_result'; 
                redirectPath = '/result_pdf.html';
                break;
            default:
                return displayError("Invalid result type specified.");
        }

        sessionStorage.setItem(storageKey, JSON.stringify(data));
        window.location.href = redirectPath;
    };


    const textCheckForm = document.getElementById('textCheckForm');
    const inputText = document.getElementById('inputText');
    const textFile = document.getElementById('textFile');
    const textDrop = document.getElementById('textDrop');

    if (textCheckForm) {
        textDrop.addEventListener('click', () => textFile.click());
        textFile.addEventListener('change', () => {
            textDrop.querySelector('p:nth-child(2)').textContent = textFile.files.length > 0
                ? `File selected: ${textFile.files[0].name}`
                : "Drag & Drop or Click to Select";
        });

        textCheckForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            toggleLoader(true);

            const textValue = inputText.value.trim();
            const uploadedFile = textFile.files[0];
            let response;
            
            try {
                if (uploadedFile) {
                    const formData = new FormData();
                    formData.append('file', uploadedFile); 
                    response = await fetch('/api/check_text', {
                        method: 'POST',
                        body: formData
                    });
                } else if (textValue) {
                    response = await fetch('/api/check_text', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ text: textValue }) 
                    });
                } else {
                    toggleLoader(false);
                    return displayError("Please enter text or upload a file.");
                }

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
                }

                const result = await response.json();
                navigateToResult('text', result);

            } catch (error) {
                toggleLoader(false);
                displayError(error.message);
            }
        });
    }

    const codeForm = document.getElementById('codeForm');
    const codeInput = document.getElementById('codeInput');
    const codeFile = document.getElementById('codeFile');
    const codeDrop = document.getElementById('codeDrop');

    if (codeForm) {
        codeDrop.addEventListener('click', () => codeFile.click());
        codeFile.addEventListener('change', () => {
            codeDrop.querySelector('p:nth-child(2)').textContent = codeFile.files.length > 0
                ? `File selected: ${codeFile.files[0].name}`
                : "Drag & Drop or Click to Upload";
        });
        codeForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            toggleLoader(true);

            const codeText = codeInput.value.trim();
            const uploadedFile = codeFile.files[0];
            let response;

            try {
                if (uploadedFile) {
                    const formData = new FormData();
                    formData.append('file', uploadedFile); 
                    response = await fetch('/api/check_code', {
                        method: 'POST',
                        body: formData
                    });
                } else if (codeText) {
                    response = await fetch('/api/check_code', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ code: codeText }) 
                    });
                } else {
                    toggleLoader(false);
                    return displayError("Please enter code or upload a file.");
                }

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
                }

                const result = await response.json();
                navigateToResult('code', result);

            } catch (error) {
                toggleLoader(false);
                displayError(error.message);
            }
        });
    }


    const pdfForm = document.getElementById('pdfForm');
    const mainPdfFile = document.getElementById('mainPdf');
    const otherPdfsFile = document.getElementById('otherPdfs');
    const mainDrop = document.getElementById('mainDrop');
    const otherDrop = document.getElementById('otherDrop');

    if (pdfForm) {
        mainDrop.addEventListener('click', () => mainPdfFile.click());
        otherDrop.addEventListener('click', () => otherPdfsFile.click());

        mainPdfFile.addEventListener('change', () => {
            mainDrop.querySelector('p:nth-child(2)').textContent = mainPdfFile.files.length > 0 
                ? `Main PDF selected: ${mainPdfFile.files[0].name}` 
                : "Drag & Drop or Click to Select Main PDF";
        });
        otherPdfsFile.addEventListener('change', () => {
            otherDrop.querySelector('p:nth-child(2)').textContent = otherPdfsFile.files.length > 0 
                ? `${otherPdfsFile.files.length} comparison file(s) selected.` 
                : "Drag & Drop or Click to Select Multiple Comparison PDFs";
        });
        
        pdfForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            toggleLoader(true);

            const mainFile = mainPdfFile.files[0];
            const otherFiles = otherPdfsFile.files;

            if (!mainFile || otherFiles.length === 0) {
                toggleLoader(false);
                return displayError("Please upload a Main PDF and at least one Comparison PDF.");
            }

            const formData = new FormData();
            formData.append('main_pdf', mainFile); 
            for (let i = 0; i < otherFiles.length; i++) {
                formData.append('pdf_files', otherFiles[i]);
            }

            try {
                const response = await fetch('/api/check_pdf', {
                    method: 'POST',
                    body: formData 
                });
                
                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
                }

                const result = await response.json();
                navigateToResult('pdf', result);

            } catch (error) {
                toggleLoader(false);
                displayError(error.message);
            }
        });
    }
});