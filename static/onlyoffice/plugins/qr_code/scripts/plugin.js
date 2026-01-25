(function (window, undefined) {
    "use strict";

    window.Asc.plugin.init = function (data) {
        console.log("QR Plugin: Initializing...");

        // Detailed logging of what we have
        console.log("QR Plugin: data param:", data);
        var info = window.Asc.plugin.info || {};
        console.log("QR Plugin: Asc.plugin.info:", info);

        var qrUrl = null;

        // Try to find the document UUID or ID from ANY possible field in OnlyOffice config
        // Method 1: Check user.group (where we explicitly put the URL)
        if (info.editorConfig && info.editorConfig.user && info.editorConfig.user.group) {
            qrUrl = info.editorConfig.user.group;
            console.log("QR Plugin: Found URL in user.group:", qrUrl);
        }

        // Method 2: Check document.key (Usually "{uuid}_{timestamp}")
        if (!qrUrl && info.document && info.document.key) {
            var keyPart = info.document.key.split('_')[0];
            // If it's a UUID or numeric ID, we can build the URL
            qrUrl = window.location.origin.replace(':8080', ':8000') + "/documents/" + keyPart + "/qr-image/";
            console.log("QR Plugin: Built URL from document.key:", qrUrl);
        }

        // Method 3: Check data parameter (passed if plugin started with data)
        if (!qrUrl && data) {
            qrUrl = window.location.origin.replace(':8080', ':8000') + "/documents/" + data + "/qr-image/";
            console.log("QR Plugin: Built URL from data:", qrUrl);
        }

        // Method 4: Hard fallback - try to find it in the parent URL
        if (!qrUrl) {
            try {
                var parentUrl = window.parent.location.href;
                var match = parentUrl.match(/\/documents\/(\d+)\/edit\//);
                if (match && match[1]) {
                    qrUrl = window.location.origin.replace(':8080', ':8000') + "/documents/" + match[1] + "/qr-image/";
                    console.log("QR Plugin: Extracted ID from parent URL:", qrUrl);
                }
            } catch (e) {
                console.log("QR Plugin: Cannot access parent URL (CORS)");
            }
        }

        if (!qrUrl) {
            console.error("QR Plugin: FAILED to find document identity");
            // Show what we found to help debug
            var debugInfo = "Data: " + JSON.stringify(data) + "\nInfo: " + (info.document ? info.document.key : "no key");
            alert("Хатогӣ: Маълумоти ҳуҷҷат ёфт нашуд.\n\nDebug: " + debugInfo);
            window.Asc.plugin.executeCommand("close", "");
            return;
        }

        console.log("QR Plugin: Final QR URL:", qrUrl);

        // Perform the insertion
        this.callCommand(function () {
            var oDocument = Api.GetDocument();
            var oParagraph = Api.CreateParagraph();
            oParagraph.SetJc("right");

            // Create image (70px converted to EMUs)
            var nSize = 70 * 9525;
            var oDrawing = Api.CreateImage(qrUrl, nSize, nSize);

            oParagraph.AddDrawing(oDrawing);
            oDocument.InsertContent([oParagraph]);
        }, true, false, function (res) {
            console.log("QR Plugin: Insertion result:", res);
        });

        // Close after a small delay
        setTimeout(function () {
            window.Asc.plugin.executeCommand("close", "");
        }, 500);
    };

    window.Asc.plugin.button = function (id) {
        this.executeCommand("close", "");
    };

})(window, undefined);
