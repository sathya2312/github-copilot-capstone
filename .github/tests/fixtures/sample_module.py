"""Sample module used as a fixture to demonstrate and test doc-sync scanning."""


def documented_function(a, b=2):
    """Adds two numbers together and returns the result."""
    return a + b


def undocumented_function(x):
    return x * 2


class SampleClass:
    """A sample class with one documented and one undocumented method."""

    def documented_method(self):
        """Returns a constant value."""
        return 42

    def undocumented_method(self):
        return None


def _private_helper():
    """Should be excluded from output by default (private, leading underscore)."""
    return True
