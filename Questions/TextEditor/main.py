
from abc import ABC, abstractmethod
from typing import List


class Command(ABC):
    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def undo(self):
        pass

class TextEditor:
    def __init__(self):
        self._text : List[str] = []
    
    def insert(self, text: str):
        self._text.append(text)
    
    def delete(self):
        if not self._text:
            raise IndexError("Nothing to delete")
        return self._text.pop()

    def get_text(self) -> str:
        return "".join(self._text)

class InsertTextCommand(Command):
    def __init__(self, editor: TextEditor, text: str):
        self.editor = editor
        self.text = text
    
    def execute(self):
        self.editor.insert(self.text)

    def undo(self):
        self.editor.delete()

class DeleteTextCommand(Command):
    def __init__(self, editor: TextEditor):
        self.editor = editor
        self.deleted_text = None #important for undo
    
    def execute(self):
        self.deleted_text = self.editor.delete()
    
    def undo(self):
        if self.deleted_text is not None:
            self.editor.insert(self.deleted_text)

class CommandManager:
    """
    Handles execution and command history.
    """

    def __init__(self):
        self.undo_stack: List[Command] = []
        self.redo_stack: List[Command] = []

    def execute_command(self, command: Command):
        """
        Execute a new command.
        Clears redo stack (important edge case).
        """
        command.execute()
        self.undo_stack.append(command)
        self.redo_stack.clear()

    def undo(self):
        if not self.undo_stack:
            return  # no-op or raise exception

        command = self.undo_stack.pop()
        command.undo()
        self.redo_stack.append(command)

    def redo(self):
        if not self.redo_stack:
            return

        command = self.redo_stack.pop()
        command.execute()
        self.undo_stack.append(command)

class TransactionCommand(Command):
    """
    Executes multiple commands as a transaction.
    Rolls back all if failure occurs.
    """

    def __init__(self, commands: List[Command]):
        self.commands = commands
        self.executed_commands: List[Command] = []

    def execute(self):
        try:
            for cmd in self.commands:
                cmd.execute()
                self.executed_commands.append(cmd)
        except Exception:
            self.undo()
            raise

    def undo(self):
        for cmd in reversed(self.executed_commands):
            cmd.undo()


editor = TextEditor()
manager = CommandManager()

manager.execute_command(InsertTextCommand(editor, "Hello"))
manager.execute_command(InsertTextCommand(editor, " "))
manager.execute_command(InsertTextCommand(editor, "World"))

print(editor.get_text())  # Hello World

manager.undo()
print(editor.get_text())  # Hello 

manager.redo()
print(editor.get_text())  # Hello World

transaction = TransactionCommand([
    InsertTextCommand(editor, "A"),
    InsertTextCommand(editor, "B"),
    InsertTextCommand(editor, "C")
])

manager.execute_command(transaction)
