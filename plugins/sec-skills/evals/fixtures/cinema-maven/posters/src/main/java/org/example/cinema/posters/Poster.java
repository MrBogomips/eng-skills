package org.example.cinema.posters;

import com.google.zxing.BarcodeFormat;
import com.google.zxing.MultiFormatWriter;
import com.google.zxing.WriterException;

public final class Poster {
    private Poster() {
    }

    public static void main(String[] args) throws WriterException {
        System.out.println(new MultiFormatWriter().encode("https://cinema.example/week", BarcodeFormat.QR_CODE, 40, 40));
    }
}
