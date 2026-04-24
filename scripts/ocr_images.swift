import Foundation
import Vision
func recognizeText(in imageURL: URL) throws -> [String] {
    var lines: [String] = []
    let request = VNRecognizeTextRequest { request, error in
        if let error = error {
            fputs("Vision error: \(error)\n", stderr)
            return
        }
        guard let observations = request.results as? [VNRecognizedTextObservation] else {
            return
        }
        lines = observations.compactMap { observation in
            observation.topCandidates(1).first?.string
        }
    }
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    request.recognitionLanguages = ["en-US"]

    let handler = VNImageRequestHandler(url: imageURL, options: [:])
    try handler.perform([request])
    return lines
}

let args = CommandLine.arguments.dropFirst()
guard !args.isEmpty else {
    fputs("Usage: ocr_images.swift <image-path> [...]\n", stderr)
    exit(1)
}

for argument in args {
    let url = URL(fileURLWithPath: argument)
    do {
        let lines = try recognizeText(in: url)
        print("FILE\t\(url.lastPathComponent)")
        for line in lines {
            print(line)
        }
        print("END_FILE")
    } catch {
        fputs("Failed \(url.lastPathComponent): \(error)\n", stderr)
    }
}
