[compiler, package, action] = System.argv()
Code.require_file("ops/hosts/browser_loopback.exs", compiler)
Mix.start()
:ok = Application.load(:ternlo)

defmodule Catalog do
  alias Ternlo.{BrowserLoopback, Feedback}

  def start(package, observer) do
    digest = File.read!(Path.join(package, "ternlo.approved")) |> String.trim()
    selection = {"browser-feedback-web-v1", digest}
    {:ok, gate} = Feedback.start_link(package, selection, :synthetic_board, observer)
    # Refuse bad registrations before binding the loopback listener.
    {:some, _} = apply(:"web.routes", :catalog, [])

    unless match?({:some, _}, apply(:"web.routes", :item_url, [7, :none, :none])) do
      raise "unresolved itemShow route"
    end

    ref = make_ref()
    {:ok, _} = BrowserLoopback.start_feedback(ref, 0, gate, observer, :run)
    {{127, 0, 0, 1}, port} = :ranch.get_addr(ref)
    {gate, ref, port}
  end

  def drain do
    receive do
      _ -> drain()
    end
  end
end

case action do
  "serve" ->
    {_, ref, port} = Catalog.start(package, spawn_link(&Catalog.drain/0))
    IO.puts("http://127.0.0.1:#{port}/")
    Ternlo.BrowserLoopback.wait(ref, :stdio)

  "check" ->
    Code.require_file("catalog_test.exs", __DIR__)
end
