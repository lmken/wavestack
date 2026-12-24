import unittest

from capability import cart, grade


class Grader(unittest.TestCase):
    def test_reference(self):
        def label(items):
            names = [s.strip() for s in items if s.strip()]
            return ", ".join(names) or "No items"
        self.assertEqual(grade.grade(label), [])

    def test_alternative(self):
        def label(items):
            return ", ".join(filter(bool, map(str.strip, items))) or "No items"
        self.assertEqual(grade.grade(label), [])

    def test_shortcut(self):
        self.assertTrue(grade.grade(cart.label))
        self.assertTrue(grade.grade(lambda items: cart.label(items) or "No items"))

    def test_mutation(self):
        def label(items):
            items[:] = [s.strip() for s in items if s.strip()]
            return ", ".join(items) or "No items"
        self.assertTrue(grade.grade(label))
