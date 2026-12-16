/** Ошибка API: код нужен, чтобы экран показал понятный текст, а не «network error». */
export class ApiError extends Error {
  code: string;
  constructor(message: string, code = "error") {
    super(message);
    this.code = code;
  }
}
