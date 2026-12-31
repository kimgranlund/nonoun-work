"""A comment inside a title is text. html.parser of Python 3.9 and 3.10 takes it out, and the one of 3.14 does not."""
import unittest

from test_audit import Site, audit


class Title(Site):
    def title(self, inside):
        self.restore()
        self.swap('guide.html', '<title>Pick a headlamp</title>', f'<title>{inside}</title>')

    def test_a_template_that_nobody_filled(self):
        """People see the comment in the tab, so it is reported as that and not as an empty title."""
        for inside, observed in (('<!-- title -->', '"<!-- title -->"'), ('', 'nothing'), ('<!-- a &amp; b -->', '"<!-- a & b -->"')):
            with self.subTest(inside):
                self.title(inside)
                self.audit('META', args=['--owner'], private=())
                self.assertEqual(self.finding('META')['observed'], observed)
        self.title('<!-- SENTINEL -->')
        self.audit('META')
        self.assertEqual(self.finding('META')['observed'], audit.HIDDEN)

    def test_a_template_that_was_filled(self):
        self.title('Pick a headlamp')
        self.audit()
        for inside in ('<!-- title -->Pick a headlamp', 'Pick a headlamp<!-- /title -->'):
            with self.subTest(inside):
                self.title(inside)
                self.audit('META')

    def test_a_comment_elsewhere_is_no_text(self):
        self.title('Pick a headlamp')
        self.swap('guide.html', '<head>', '<head><!-- a --><style>/* <!-- b --> */</style>')
        self.swap('guide.html', '<body>', '<body><!-- c -->')
        self.audit()


if __name__ == '__main__':
    unittest.main()
