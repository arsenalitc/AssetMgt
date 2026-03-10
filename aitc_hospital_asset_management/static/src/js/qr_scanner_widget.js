/** @odoo-module **/

import { Component, useState, onMounted, onWillUnmount } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { Many2OneField } from "@web/views/fields/many2one/many2one_field";
import { useService } from "@web/core/utils/hooks";

/**
 * QR/Barcode Scanner Widget for Hospital Asset Management
 * Extends Many2OneField to provide scanning capabilities for equipment lookup
 * Compatible with Odoo 19 (OWL 3)
 */
class QRScannerField extends Many2OneField {
    static template = "aitc_hospital_asset_management.QRScannerField";

    setup() {
        super.setup();

        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            isScanning: false,
            isCameraActive: false,
            permissionGranted: false,
            permissionDenied: false,
            lastScannedCode: null,
            errorMessage: null,
            successMessage: null,
            isLoading: false,
        });

        // Camera and scanning properties
        this.videoElement = null;
        this.canvasElement = null;
        this.stream = null;
        this.scanInterval = null;
        this.barcodeDetector = null;

        // Bind methods
        this.onStartScan = this.onStartScan.bind(this);
        this.onStopScan = this.onStopScan.bind(this);
        this.onManualEntry = this.onManualEntry.bind(this);
        this.scanFrame = this.scanFrame.bind(this);

        // Check for Barcode Detection API support
        this.checkBarcodeAPISupport();

        // Cleanup on unmount
        onWillUnmount(() => {
            this.cleanup();
        });
    }

    /**
     * Check if Barcode Detection API is available
     */
    async checkBarcodeAPISupport() {
        if ('BarcodeDetector' in window) {
            try {
                const formats = await window.BarcodeDetector.getSupportedFormats();
                if (formats && formats.length > 0) {
                    this.barcodeDetector = new window.BarcodeDetector({
                        formats: formats
                    });
                }
            } catch (error) {
                console.warn("Barcode Detection API not fully supported:", error);
            }
        }
    }

    /**
     * Start the QR/Barcode scanning process
     */
    async onStartScan() {
        this.state.errorMessage = null;
        this.state.successMessage = null;
        this.state.isLoading = true;

        try {
            // Request camera permission
            const stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    facingMode: { ideal: "environment" }, // Prefer rear camera on mobile
                    width: { ideal: 1280 },
                    height: { ideal: 720 }
                }
            });

            this.stream = stream;
            this.state.permissionGranted = true;
            this.state.permissionDenied = false;
            this.state.isCameraActive = true;
            this.state.isScanning = true;
            this.state.isLoading = false;

            // Wait for next render cycle to access video element
            await new Promise(resolve => setTimeout(resolve, 100));

            // Get video element and start stream
            const videoRef = this.__owl__.refs.videoElement;
            if (videoRef) {
                this.videoElement = videoRef;
                this.videoElement.srcObject = stream;
                await this.videoElement.play();

                // Start scanning
                this.startScanning();
            } else {
                throw new Error("Video element not found");
            }

        } catch (error) {
            console.error("Camera access error:", error);
            this.state.isLoading = false;

            if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
                this.state.permissionDenied = true;
                this.state.errorMessage = "Camera permission denied. Please allow camera access and try again.";
            } else if (error.name === 'NotFoundError') {
                this.state.errorMessage = "No camera found on this device.";
            } else if (error.name === 'NotReadableError') {
                this.state.errorMessage = "Camera is already in use by another application.";
            } else {
                this.state.errorMessage = `Camera error: ${error.message}`;
            }

            this.notification.add(this.state.errorMessage, {
                type: "warning",
                title: "Camera Access Failed"
            });
        }
    }

    /**
     * Stop scanning and release camera
     */
    onStopScan() {
        this.cleanup();
        this.state.isScanning = false;
        this.state.isCameraActive = false;
    }

    /**
     * Start the scanning loop
     */
    startScanning() {
        if (!this.videoElement) return;

        // Create canvas for frame capture
        const canvasRef = this.__owl__.refs.canvasElement;
        if (canvasRef) {
            this.canvasElement = canvasRef;
            this.canvasElement.width = this.videoElement.videoWidth;
            this.canvasElement.height = this.videoElement.videoHeight;
        }

        // Start scanning interval
        this.scanInterval = setInterval(() => {
            this.scanFrame();
        }, 300); // Scan every 300ms
    }

    /**
     * Scan a single frame for barcodes/QR codes
     */
    async scanFrame() {
        if (!this.videoElement || !this.canvasElement || this.videoElement.readyState !== this.videoElement.HAVE_ENOUGH_DATA) {
            return;
        }

        const context = this.canvasElement.getContext('2d');
        context.drawImage(this.videoElement, 0, 0, this.canvasElement.width, this.canvasElement.height);

        try {
            // Try Barcode Detection API first
            if (this.barcodeDetector) {
                const barcodes = await this.barcodeDetector.detect(this.canvasElement);
                if (barcodes && barcodes.length > 0) {
                    const code = barcodes[0].rawValue;
                    await this.onCodeDetected(code);
                    return;
                }
            }

            // Fallback: Try to use ZXing library if available
            if (window.ZXing) {
                const imageData = context.getImageData(0, 0, this.canvasElement.width, this.canvasElement.height);
                const code = this.decodeWithZXing(imageData);
                if (code) {
                    await this.onCodeDetected(code);
                    return;
                }
            }

        } catch (error) {
            console.error("Scanning error:", error);
        }
    }

    /**
     * Fallback decoder using ZXing (if available)
     */
    decodeWithZXing(imageData) {
        // This is a placeholder for ZXing integration
        // You would need to include the ZXing library separately
        // For now, return null to indicate no code found
        return null;
    }

    /**
     * Handle detected barcode/QR code
     */
    async onCodeDetected(code) {
        if (!code || code === this.state.lastScannedCode) {
            return; // Ignore duplicate scans
        }

        this.state.lastScannedCode = code;
        this.state.isLoading = true;

        // Stop scanning temporarily
        if (this.scanInterval) {
            clearInterval(this.scanInterval);
            this.scanInterval = null;
        }

        try {
            // Search for equipment by barcode/QR code
            const equipmentIds = await this.orm.search(
                "hospital.equipment",
                ["|", ["barcode", "=", code], ["qr_code", "=", code]],
                { limit: 1 }
            );

            if (equipmentIds && equipmentIds.length > 0) {
                // Equipment found - set the value
                const equipment = await this.orm.read(
                    "hospital.equipment",
                    equipmentIds,
                    ["id", "display_name"]
                );

                if (equipment && equipment.length > 0) {
                    // Update the Many2One field value
                    await this.props.record.update({
                        [this.props.name]: [equipment[0].id, equipment[0].display_name]
                    });

                    this.state.successMessage = `Equipment found: ${equipment[0].display_name}`;
                    this.notification.add(this.state.successMessage, {
                        type: "success",
                        title: "Scan Successful"
                    });

                    // Stop scanning after successful detection
                    setTimeout(() => {
                        this.onStopScan();
                    }, 1500);
                }
            } else {
                // No equipment found
                this.state.errorMessage = `No equipment found with code: ${code}`;
                this.notification.add(this.state.errorMessage, {
                    type: "warning",
                    title: "Equipment Not Found"
                });

                // Resume scanning after 2 seconds
                setTimeout(() => {
                    this.state.lastScannedCode = null;
                    this.state.errorMessage = null;
                    if (this.state.isScanning) {
                        this.startScanning();
                    }
                }, 2000);
            }

        } catch (error) {
            console.error("Equipment lookup error:", error);
            this.state.errorMessage = `Lookup failed: ${error.message}`;
            this.notification.add(this.state.errorMessage, {
                type: "danger",
                title: "Error"
            });

            // Resume scanning after error
            setTimeout(() => {
                this.state.lastScannedCode = null;
                this.state.errorMessage = null;
                if (this.state.isScanning) {
                    this.startScanning();
                }
            }, 2000);
        } finally {
            this.state.isLoading = false;
        }
    }

    /**
     * Fallback to manual entry
     */
    onManualEntry() {
        this.onStopScan();
        // The standard Many2One field will handle manual entry
    }

    /**
     * Cleanup camera and scanning resources
     */
    cleanup() {
        // Stop scanning interval
        if (this.scanInterval) {
            clearInterval(this.scanInterval);
            this.scanInterval = null;
        }

        // Stop video stream
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }

        // Clear video element
        if (this.videoElement) {
            this.videoElement.srcObject = null;
            this.videoElement = null;
        }

        this.canvasElement = null;
    }

    /**
     * Check if camera is supported
     */
    get isCameraSupported() {
        return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
    }

    /**
     * Check if scanning is available
     */
    get canScan() {
        return this.isCameraSupported && !this.props.readonly;
    }
}

// Template definition
QRScannerField.template = "aitc_hospital_asset_management.QRScannerField";

// Register the field
registry.category("fields").add("qr_scanner", QRScannerField);

// Export for use in other modules
export default QRScannerField;
