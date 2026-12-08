package dk.darkfleet.core

/**
 * Unit 2 artifact: an immutable linked list (the classic Scala "ConsList").
 *
 * Vessel tracks are built by prepending points as we scan a vessel's pings in
 * reverse time order, which is exactly the use case a cons list is made for:
 * O(1) prepend, structural sharing, nothing ever mutated - the same
 * immutability argument as RDDs themselves.
 */
sealed trait ConsList[+A] {
  def head: A
  def tail: ConsList[A]
  def isEmpty: Boolean
  def length: Int
  def map[B](f: A => B): ConsList[B]
  def foldLeft[B](z: B)(f: (B, A) => B): B          // tail recursive
  def toSeq: Seq[A] = foldLeft(Vector.empty[A])((acc, a) => acc :+ a).reverse
}
case object CNil extends ConsList[Nothing] {
  def head: Nothing = throw new NoSuchElementException("CNil.head")
  def tail: ConsList[Nothing] = throw new NoSuchElementException("CNil.tail")
  def isEmpty: Boolean = true
  def length: Int = 0
  def map[B](f: Nothing => B): ConsList[B] = this
  def foldLeft[B](z: B)(f: (B, Nothing) => B): B = z
}
final case class Cons[A](head: A, tail: ConsList[A] = CNil) extends ConsList[A] {
  def isEmpty: Boolean = false
  def length: Int = 1 + tail.length                       // structural recursion
  def map[B](f: A => B): ConsList[B] = Cons(f(head), tail.map(f))
  def foldLeft[B](z: B)(f: (B, A) => B): B = {           // tail recursion (Unit 1 topic)
    @annotation.tailrec
    def loop(rest: ConsList[A], acc: B): B = rest match {
      case CNil => acc
      case Cons(h, t) => loop(t, f(acc, h))
    }
    loop(this, z)
  }
}

object ConsList {
  def apply[A](xs: A*): ConsList[A] = xs.foldRight(CNil: ConsList[A])(Cons(_, _))
}
