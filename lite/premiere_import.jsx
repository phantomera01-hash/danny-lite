// premiere_import.jsx — SAMPLE. Danny generates a fresh copy of this
// for YOUR folder when you say: import videos from <folder> into premiere
// (saved as <folder>\premiere_import.jsx).
//
// HOW TO RUN (Danny ye khud nahi kar sakta):
//   1) Premiere Pro me ek project kholo (project open hona LAZMI hai).
//   2) File > Scripts > Run Script File... > premiere_import.jsx select karo.
//   3) Videos import ho kar "Danny Sequence" ban jayegi, clips V1 par lagenge.
//
// LIMITS (seedha seedha):
//   * Ye ExtendScript (legacy) hai. Premiere 25.6+ me CEP purana ho raha hai,
//     UXP aa raha hai — future version me ye toot sakta hai.
//   * Sirf import + sequence + clips lagana. Colour, transitions, effects,
//     audio mixing, export — ye sab manual karna padega.
//   * Premiere Pro khud 3-4 GB se bahut zyada RAM lega. 3-4 GB budget sirf
//     Danny ka hai, Danny + Premiere ka nahi.
//   * Is sample me file paths EXAMPLE hain — apni files ke liye Danny se
//     generate karwao, is file ko haath se edit mat karo.
#target premierepro
app.enableQE();
if (!app.project) {
    alert("Pehle Premiere me ek project kholo!");
} else {
    var files = [
        "C:\\Users\\Anas\\Videos\\clip1.mp4",
        "C:\\Users\\Anas\\Videos\\clip2.mp4"
    ];
    var imported = app.project.importFiles(files, false, app.project.getInsertionBin());
    if (imported && imported.length > 0) {
        var seq = app.project.createNewSequence("Danny Sequence", imported[0]);
        if (seq) {
            var t = 0;
            for (var i = 1; i < imported.length; i++) {
                var item = seq.videoTracks[0].overwriteClip(imported[i], t);
                if (item) { t = item.end.seconds; }
            }
            alert("Danny Lite: " + imported.length + " clips import ho gaye.");
        }
    } else {
        alert("Import nahi hua — file paths check karo.");
    }
}
