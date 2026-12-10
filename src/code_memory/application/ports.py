from abc import ABC, abstractmethod


class LibraryRepository(ABC):
    @abstractmethod
    def tasks(self):
        raise NotImplementedError

    @abstractmethod
    def save_task(self, task):
        raise NotImplementedError

    @abstractmethod
    def save_solution(self, solution):
        raise NotImplementedError

    @abstractmethod
    def save_snippet(self, snippet):
        raise NotImplementedError

    @abstractmethod
    def snippets(self):
        raise NotImplementedError

    @abstractmethod
    def snippet(self, id):
        raise NotImplementedError

    @abstractmethod
    def attach(self, solution_id, snippet_id):
        raise NotImplementedError

    @abstractmethod
    def detach(self, solution_id, snippet_id):
        raise NotImplementedError

    @abstractmethod
    def delete(self, entity, id):
        raise NotImplementedError


class LearningRepository(ABC):
    @abstractmethod
    def error_memory(self, snippet_id):
        raise NotImplementedError

    @abstractmethod
    def save_error_memory(self, snippet_id, memory):
        raise NotImplementedError

    @abstractmethod
    def save_progress(self, snippet):
        raise NotImplementedError

    @abstractmethod
    def record(self, record):
        raise NotImplementedError

    @abstractmethod
    def history(self):
        raise NotImplementedError


class RepetitionRepository(ABC):
    @abstractmethod
    def card(self, snippet_id):
        raise NotImplementedError

    @abstractmethod
    def save_card(self, card):
        raise NotImplementedError

    @abstractmethod
    def cards(self):
        raise NotImplementedError

    @abstractmethod
    def save_event(self, event):
        raise NotImplementedError

    @abstractmethod
    def events(self, snippet_id):
        raise NotImplementedError

    @abstractmethod
    def reset_card(self, snippet_id):
        raise NotImplementedError

    @abstractmethod
    def snippet_time(self, snippet_id):
        raise NotImplementedError

    @abstractmethod
    def save_snippet_time(self, snippet_id, seconds, opened_at=None):
        raise NotImplementedError


class ProfileRepository(ABC):
    @abstractmethod
    def student(self):
        raise NotImplementedError

    @abstractmethod
    def save_student(self, student):
        raise NotImplementedError

    @abstractmethod
    def preference(self, key, default):
        raise NotImplementedError

    @abstractmethod
    def save_preference(self, key, value):
        raise NotImplementedError


class UnitOfWork(ABC):
    @abstractmethod
    def __enter__(self):
        raise NotImplementedError

    @abstractmethod
    def __exit__(self, exc_type, exc, traceback):
        raise NotImplementedError


class ProblemProviderPort(ABC):
    @abstractmethod
    def fetch(self, reference):
        raise NotImplementedError


class ProblemRepository(ABC):
    @abstractmethod
    def save(self, problem):
        raise NotImplementedError

    @abstractmethod
    def get(self, task_id):
        raise NotImplementedError
