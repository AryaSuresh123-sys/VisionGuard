const UploadManager = {
    init() {
        const dropZone = document.getElementById('image-drop-zone');
        const input = document.getElementById('image-input');

        dropZone?.addEventListener('click', () => input.click());
        input?.addEventListener('change', (e) => this.handleFile(e.target.files[0]));
    },

    async handleFile(file) {
        if (!file) return;

        const formData = new FormData();
        formData.append('file', file);

        TrafficApp.Toast.show("Processing with YOLOv11...", "info");

        try {
            const result = await TrafficApp.API.uploadImage(formData);
            if (result.success) {
                this.renderResults(result);
            }
        } catch (e) {
            TrafficApp.Toast.error("Upload Failed");
        }
    },

    renderResults(data) {
        const container = document.getElementById('detection-results');
        container.innerHTML = `<h3>Detected Violations (${data.count})</h3>`;
        
        data.violations.forEach(v => {
            const card = document.createElement('div');
            card.className = 'violation-card';
            card.innerHTML = `
                <div class="v-header">
                    <span class="v-type">${v.type.replace('_', ' ')}</span>
                    <span class="v-id">#${v.id}</span>
                </div>
                <div class="v-body">
                    <p>Riders: <strong>${v.riders}</strong></p>
                    <img src="${v.evidence}" class="evidence-thumb" alt="Evidence">
                </div>
            `;
            container.appendChild(card);
        });
        
        document.getElementById('results-section').classList.add('active');
        TrafficApp.Toast.success("Analysis Complete");
    }
};