function copyShortUrl() {
    const shortUrl = document.getElementById('short-url');
    if (!shortUrl) return;
    navigator.clipboard.writeText(shortUrl.textContent.trim())
        .then(() => {
            if (typeof showNotification === 'function') {
                showNotification('Short link copied to clipboard', 'success', 3000);
            }
            const copySpan = document.querySelector('.copy-button span');
            if (copySpan) {
                const prev = copySpan.textContent;
                copySpan.textContent = 'Copied';
                setTimeout(() => { copySpan.textContent = prev; }, 1500);
            }
        })
        .catch((error) => {
            console.error('Error copying short URL:', error);
            if (typeof showNotification === 'function') {
                showNotification('Could not copy link automatically', 'error');
            }
        });
}

function downloadQRCode() {
    const qrcode = document.getElementById('qrcode');
    if (!qrcode) return;
    fetch(qrcode.src)
        .then((res) => res.blob())
        .then((blob) => {
            const link = document.createElement('a');
            link.href = URL.createObjectURL(blob);
            link.download = 'snaplink-qr.png';
            link.click();
            URL.revokeObjectURL(link.href);
        })
        .catch((error) => {
            console.error('Error downloading QR code:', error);
        });
}

function shortenAnotherLink() {
    window.location.href = '/';
}

document.addEventListener('DOMContentLoaded', () => {
    const qrcodeContainer = document.getElementById('qr-code-container');
    if (qrcodeContainer) {
        qrcodeContainer.addEventListener('click', downloadQRCode);
        qrcodeContainer.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                downloadQRCode();
            }
        });
    }

    const copyButton = document.querySelector('.copy-button');
    if (copyButton) {
        copyButton.addEventListener('click', copyShortUrl);
    }
});
