from django.core.mail.backends.console import EmailBackend as ConsoleEmailBackend


class EmailBackend(ConsoleEmailBackend):
    def write_message(self, message):
        self.stream.write(message.body)
        self.stream.write("\n" + "-" * 79 + "\n")