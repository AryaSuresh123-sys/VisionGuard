const LiveDetection = {
    isStreaming: false,
    elements: {},

    init() {
        this.elements = {
            video: document.getElementById('video-feed'),
            placeholder: document.getElementById('camera-placeholder'),
            startBtn: document.getElementById('start-camera-btn'),
            stopBtn: document.getElementById('stop-camera-btn'),
            vCount: document.getElementById('violation-live-count')
        };
        this.bindEvents();
    },

    bindEvents() {
        this.elements.startBtn?.addEventListener('click', () => this.toggle(true));
        this.elements.stopBtn?.addEventListener('click', () => this.toggle(false));
    },

    async toggle(start) {
        try {
            if (start) {
                const res = await TrafficApp.API.startCamera();
                if (res.success) {
                    this.isStreaming = true;
                    this.elements.video.src = `${CONFIG.API_BASE_URL}/video_feed`;
                    this.elements.video.classList.remove('hidden');
                    this.elements.placeholder.classList.add('hidden');
                    TrafficApp.Toast.success("YOLOv11 Engine Active");
                    this.startPolling();
                }
            } else {
                await TrafficApp.API.stopCamera();
                this.isStreaming = false;
                this.elements.video.src = "";
                this.elements.video.classList.add('hidden');
                this.elements.placeholder.classList.remove('hidden');
            }
        } catch (e) {
            TrafficApp.Toast.error("Camera Connection Failed");
        }
    },

    startPolling() {
        if (!this.isStreaming) return;
        // Update statistics every 3 seconds
        TrafficApp.API.getStats().then(data => {
            if (data.success) {
                this.elements.vCount.innerText = data.stats.total_violations;
            }
            setTimeout(() => this.startPolling(), 3000);
        });
    }
};